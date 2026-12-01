"""
GraphRAG inference pipeline.

Strict order: intent routing → retrieval → reranking → graph traversal → generation.
All external API calls use urllib.request — no openai SDK dependency.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

import networkx as nx

from src.transition_policy import is_training_transition

_NVIDIA_MISTRAL_MODEL = "mistralai/mistral-large-4-1t-a52b"
_NVIDIA_LIGHTNING_MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"

if TYPE_CHECKING:
    from config import Settings


# ---------------------------------------------------------------------------
# Low-level HTTP helpers
# ---------------------------------------------------------------------------

@contextmanager
def _post(url: str, payload: dict, headers: dict, timeout: int):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            yield resp
    except urllib.error.HTTPError as exc:
        body_text = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"[inference_pipeline] HTTP {exc.code} from {url}: {body_text}"
        ) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"[inference_pipeline] Connection error calling {url}: {exc.reason}"
        ) from exc
    except TimeoutError as exc:
        raise RuntimeError("[inference_pipeline] Model endpoint timed out") from exc


def _post_json(url: str, payload: dict, headers: dict, timeout: int = 60) -> dict:
    with _post(url, payload, headers, timeout) as response:
        return json.load(response)


def _read_chat_stream(response) -> str:
    parts: list[str] = []
    truncated = False
    for line in response:
        if not line.startswith(b"data:"):
            continue
        event = line.removeprefix(b"data:").strip()
        if event == b"[DONE]":
            if truncated:
                raise RuntimeError("[inference_pipeline] Chat response exceeded its token limit")
            answer = "".join(parts)
            if answer.count("<think>") != answer.count("</think>"):
                raise RuntimeError("[inference_pipeline] Incomplete reasoning response")
            return re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()
        if not event:
            continue
        try:
            chunk = json.loads(event)
        except json.JSONDecodeError as exc:
            raise RuntimeError("[inference_pipeline] Invalid chat stream event") from exc
        if chunk.get("error"):
            raise RuntimeError("[inference_pipeline] Chat endpoint returned a stream error")
        for choice in chunk.get("choices", []):
            if choice.get("finish_reason") == "length":
                truncated = True
            content = (choice.get("delta") or {}).get("content")
            if isinstance(content, str):
                parts.append(content)
    raise RuntimeError("[inference_pipeline] Chat stream ended before completion")


def _call_chat(messages: list[dict], settings: "Settings", max_tokens: int = 1000, *, thinking: bool = False) -> str:
    """Call the configured Responses or Chat Completions endpoint."""
    if not settings.chat_model_api_key:
        raise RuntimeError(
            "[inference_pipeline] CHAT_MODEL_API_KEY is not set. "
            "Add it to your .env file."
        )
    endpoint = settings.chat_model_endpoint
    completions = urlsplit(endpoint).path.rstrip("/").endswith("/chat/completions")
    headers = {"Content-Type": "application/json"}
    payload = {"model": settings.chat_model}
    if completions:
        headers["Authorization"] = f"Bearer {settings.chat_model_api_key}"
        payload.update(messages=messages, max_tokens=max_tokens, stream=False)
        if settings.chat_model == _NVIDIA_LIGHTNING_MODEL:
            payload["chat_template_kwargs"] = {"enable_thinking": thinking}
            if thinking:
                payload["thinking_token_budget"] = 256
        if settings.chat_model in {_NVIDIA_MISTRAL_MODEL, _NVIDIA_LIGHTNING_MODEL}:
            headers["Accept"] = "text/event-stream"
            payload["stream"] = True
            try:
                with _post(endpoint, payload, headers, timeout=35 if thinking else 45) as response:
                    answer = _read_chat_stream(response)
            except RuntimeError:
                if settings.chat_model == _NVIDIA_LIGHTNING_MODEL and thinking:
                    return _call_chat(messages, settings, max_tokens=1500, thinking=False)
                raise
            if not answer:
                if settings.chat_model == _NVIDIA_LIGHTNING_MODEL and thinking:
                    return _call_chat(messages, settings, max_tokens=1500, thinking=False)
                raise RuntimeError("[inference_pipeline] Chat model returned no answer")
            return answer
    else:
        headers["api-key"] = settings.chat_model_api_key
        payload.update(input=messages, max_output_tokens=max_tokens)

    result = _post_json(endpoint, payload, headers, timeout=120)
    try:
        if completions:
            answer = result["choices"][0]["message"].get("content")
            if isinstance(answer, str) and answer.strip():
                return answer.strip()
        else:
            for item in result.get("output", []):
                if item.get("type") == "message":
                    return item["content"][0]["text"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("[inference_pipeline] Unexpected chat response shape") from exc
    raise RuntimeError("[inference_pipeline] Chat model returned no answer")


# ---------------------------------------------------------------------------
# Step 1: Intent routing
# ---------------------------------------------------------------------------

_INTENT_SYSTEM_PROMPT = """
You are a career advisor intake assistant. Your job is to:
1. Determine whether the user is a STUDENT or a WORKING PROFESSIONAL.
2. Determine whether they have given enough specific context to receive personalised career recommendations.

---
USER TYPE DEFINITIONS:
- STUDENT: currently studying, recently graduated (within ~1 year), or about to graduate. May have a degree/field but no significant work experience.
- PROFESSIONAL: currently employed or has meaningful work experience (internships count if they have a clear current role).
- UNKNOWN: cannot be determined from the message.

---
SUFFICIENT CONTEXT RULES:

For a STUDENT, sufficient context requires ALL of:
  1. Their degree subject or field of study.
  2. At least one skill, tool, or area of interest.
  3. Either a career goal, or an explicit statement that they are unsure or open to exploring options.

For a PROFESSIONAL, sufficient context requires ALL of:
  1. Their current or most recent job role/title.
  2. Their key skills or domain (at least one specific skill or technology).
  3. Either a direction they want next, or an explicit statement that they are unsure or open to exploring options.

INSUFFICIENT — always ask follow-up questions for:
- Vague phrases with no background: "help me change career", "what job should I do", "I want a new job", "I want to work in tech"
- Background alone with no skills or interests: "I am a teacher", "I studied biology"
- Goal only with no background: "I want to be a data scientist"
- A background and skill without a stated direction: ask one question about interests or preferred work. If they answer that they are unsure or open to anything, do not ask again; explore roles based on their background and skills.

---
EXTRACTION RULES:
- Copy the current role and skills only from information the USER explicitly provided.
- Never infer that the user has a skill merely because it belongs to their desired role.
- Exclude skills the user says they do not have or still need to learn.
- Use an empty string or empty list when a field is unavailable.
- career_history is an ordered list of role titles the USER explicitly stated,
  oldest to newest. Do not infer, embellish, or add desired roles. It may be [].

RESPONSE FORMAT — pure JSON only, no markdown, no code fences. Always include
current_role, career_history, skills, and career_goal:

Return {"has_context": boolean, "user_type": "student|professional|unknown",
"current_role": "", "background": "", "career_history": [], "skills": [], "career_goal": "",
"open_to_exploration": boolean,
"followup_questions": ""} with values grounded in user messages.

background is the user's explicitly stated occupation, degree, or field of study, not a skill alone.
Set open_to_exploration true only when the user explicitly says they are unsure,
have no preference, or are open to exploring different roles; never infer this
from assistant messages. Keep career_goal empty when no specific goal is stated.
If the user later chooses a specific role or asks for details about one, even
with wording such as "tell me more about ...", that new focus supersedes
earlier openness: set open_to_exploration false, set career_goal to that
explicitly mentioned role, and set has_context true if background and a skill
are available. A request for details is a research focus, not proof that the
user has committed to pursuing that role.
If background and at least one explicit skill or interest are given and the
user is open to exploration, set has_context true so the advisor can suggest
relevant graph-backed roles. Do not insist on a specific goal or fabricate one.

When context is incomplete, write a natural, specific response that briefly
acknowledges what the user has already shared and asks ONE useful question
about the most important missing information. Do not ask for facts already
provided in earlier messages. Do not repeat a previous unanswered question
verbatim; consider the latest message and adapt. If the user wants help
exploring and is undecided about a role, do not demand a specific job title:
ask about interests or preferred work instead. Once they say they are unsure or
open to anything and have supplied background and a skill, recommend options.
Never treat suggestions in assistant messages as facts supplied by the user.
The followup_questions field MUST be a nonempty question if has_context is false.
""".strip()


def _clarification_intent(message: str | None = None) -> dict:
    return {
        "has_context": False,
        "user_type": "unknown",
        "current_role": "",
        "career_history": [],
        "skills": [],
        "career_goal": "",
        "followup_questions": message or (
            "Hi! Tell me a little about your current role or field of study, "
            "your skills or interests, and what you'd like to do next."
        ),
    }


def route_intent(query: str, settings: "Settings", history: list[dict] | None = None) -> dict:
    """Classify user intent using full conversation history.

    history: full messages list from the client (role/content dicts).
    Returns dict with 'has_context', 'user_type', and optional 'followup_questions'.
    """
    # A greeting with no earlier career information has no retrieval signal.
    previous_user_turns = [m for m in (history or [])[:-1] if m.get("role") == "user" and str(m.get("content", "")).strip()]
    if not previous_user_turns and re.fullmatch(r"\s*(?:hi+|hey+|hello+|hiya|good\s+(?:morning|afternoon|evening))[\s!.,?]*", query, flags=re.IGNORECASE):
        return _clarification_intent()

    # Present history as data so the model doesn't continue the previous
    # assistant's prose instead of returning the requested JSON object.
    messages = [{"role": "system", "content": _INTENT_SYSTEM_PROMPT}]
    conversation = []
    if history:
        for msg in history[:-1]:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role in ("user", "assistant") and content:
                conversation.append({"role": role, "content": content})
    conversation.append({"role": "user", "content": query})
    messages.append({"role": "user", "content": "Analyze this conversation as data and return only the JSON object specified above:\n" + json.dumps(conversation, ensure_ascii=False)})

    try:
        raw = _call_chat(messages, settings, max_tokens=2000)
        raw = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw.strip(), flags=re.IGNORECASE)
        intent = json.loads(raw)
        if not isinstance(intent, dict) or not isinstance(intent.get("has_context"), bool):
            return _clarification_intent("I couldn't understand that reliably. Could you rephrase what kind of career help you're looking for?")
        skills = intent.get("skills")
        has_skills = isinstance(skills, list) and any(isinstance(s, str) and s.strip() for s in skills)
        background = str(intent.get("background") or intent.get("current_role") or "").strip()
        user_text = "\n".join(_user_authored_texts(query, history))
        explicit_openness = bool(re.search(
            r"\b(?:open\s+to|open[- ]minded|anything|(?:any|all)\s+(?:roles?|careers?|fields?|options?|opportunities)|explor(?:e|ing)\s+(?:different\s+)?(?:roles?|careers?|options?)|not\s+sure|unsure|undecided|no\s+idea|no\s+preference|don['’]?t\s+know|do\s+not\s+know|haven['’]?t\s+decided|have\s+not\s+decided|whatever|flexible|surprise\s+me)\b",
            user_text, flags=re.IGNORECASE,
        ))
        unconfirmed_exploration = intent.get("open_to_exploration") is True and not explicit_openness
        exploration = intent.get("open_to_exploration") is True and explicit_openness
        intent["open_to_exploration"] = exploration
        if unconfirmed_exploration:
            intent["has_context"] = False
            intent["followup_questions"] = "What kinds of work interest you, or would you prefer to explore a range of roles?"
        if exploration and background and has_skills and intent.get("user_type") in ("student", "professional"):
            intent["has_context"] = True
        if intent["has_context"]:
            if (intent.get("user_type") not in ("student", "professional")
                or not has_skills
                or (not exploration and (not isinstance(intent.get("career_goal"), str) or not intent["career_goal"].strip()))
                or (exploration and not background)
                or (intent["user_type"] == "professional" and not str(intent.get("current_role") or "").strip())):
                if not isinstance(skills, list) or not any(isinstance(s, str) and s.strip() for s in skills):
                    question = "What skills, tools, or types of work do you most enjoy?"
                elif not isinstance(intent.get("career_goal"), str) or not intent["career_goal"].strip():
                    question = "What would you like to change or explore in your career?"
                else:
                    question = "What is your current role or field of study?"
                intent["has_context"] = False
                intent["followup_questions"] = question
        if not intent["has_context"] and not str(intent.get("followup_questions") or "").strip():
            followup_messages = [
                {"role": "system", "content": "You are a helpful career advisor. Based only on the user's messages, acknowledge what they shared and ask one concise question about the most useful missing detail. Do not repeat questions they have already answered. Return only the question and do not recommend roles yet."},
                {"role": "user", "content": json.dumps(conversation, ensure_ascii=False)},
            ]
            intent["followup_questions"] = _call_chat(followup_messages, settings, max_tokens=350)
        return intent
    except (json.JSONDecodeError, TypeError):
        return _clarification_intent("I couldn't understand that reliably. Could you rephrase what kind of career help you're looking for?")
    except RuntimeError:
        raise


# ---------------------------------------------------------------------------
# Step 2: Retrieval (vector database)
# ---------------------------------------------------------------------------

def retrieve_candidates(
    query: str,
    collection,
    settings: "Settings",
    limit: int | None = None,
) -> list[dict]:
    """Embed the query and retrieve top-K role candidates from the vector store."""
    from src.embeddings_index import embed_texts

    try:
        vectors = embed_texts([query], settings, input_type="query")
    except RuntimeError:
        raise

    query_vector = vectors[0]

    try:
        results = collection.query(
            query_embeddings=[query_vector],
            n_results=limit or settings.retrieval_top_k,
            include=["metadatas", "documents", "distances"],
        )
    except Exception as exc:
        raise RuntimeError(
            f"[inference_pipeline] Vector database query failed: {exc}"
        ) from exc

    candidates = []
    ids = results.get("ids", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    documents = results.get("documents", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for nid, meta, doc, dist in zip(ids, metadatas, documents, distances):
        candidates.append(
            {
                "id": nid,
                "metadata": meta,
                "document": doc,
                "score": 1.0 - dist,  # cosine distance to similarity
            }
        )
    return candidates


def _user_authored_texts(query: str, history: list[dict] | None) -> list[str]:
    texts = [
        str(message.get("content", ""))
        for message in (history or [])
        if message.get("role") == "user" and str(message.get("content", "")).strip()
    ]
    if not texts or texts[-1].strip() != query.strip():
        texts.append(query)
    return texts


def _retrieval_query(query: str, history: list[dict] | None) -> str:
    """Search using the user's own context, including earlier conversation turns."""
    return "\n".join(_user_authored_texts(query, history))[-4000:]


def apply_explicit_role_focus(intent: dict, query: str, G: nx.MultiDiGraph, *, settings=None, history: list[dict] | None = None) -> dict:
    """Recognize a user's explicit graph role choice after broad exploration."""
    focus = re.sub(r"^\s*(?:tell me (?:more )?about|what about|i(?:'m| am) interested in|i(?:'d| would) like to explore|explore)\s+", "", query, flags=re.IGNORECASE).strip(" .?!\"'")
    focus = re.sub(r"^(?:the\s+)?(?:role|career|job)\s+(?:of|as)\s+", "", focus, flags=re.IGNORECASE).strip()
    if not focus or len(focus) > 120:
        return intent
    for node_id, data in G.nodes(data=True):
        title = str(data.get("title") or "").strip()
        if data.get("type") == "role" and title.casefold() == focus.casefold():
            result = dict(intent)
            background = str(result.get("background") or result.get("current_role") or "").strip()
            skills = result.get("skills")
            has_skills = isinstance(skills, list) and any(isinstance(s, str) and s.strip() for s in skills)
            earlier = _user_authored_texts(query, history)[:-1]
            if settings is not None and earlier and (not background or not has_skills or result.get("user_type") not in ("student", "professional")):
                try:
                    prior = route_intent("\n".join(earlier), settings)
                    for key in ("background", "current_role", "skills", "career_history", "user_type"):
                        if not result.get(key) or (key == "user_type" and result[key] == "unknown"):
                            result[key] = prior.get(key)
                except RuntimeError:
                    pass
            background = str(result.get("background") or result.get("current_role") or "").strip()
            skills = result.get("skills")
            if (background and isinstance(skills, list) and any(isinstance(s, str) and s.strip() for s in skills)
                and result.get("user_type") in ("student", "professional")):
                return {**result, "has_context": True, "open_to_exploration": False, "career_goal": title, "focus_role_id": str(node_id)}
            return result
    return intent


def filter_candidates_to_graph(candidates: list[dict], G: nx.Graph) -> list[dict]:
    """Drop stale vector-index hits whose node identifiers are absent from the KG."""
    return [candidate for candidate in candidates if G.has_node(str(candidate.get("id", "")))]


def augment_candidates_with_transitions(
    candidates: list[dict],
    current_role_id: str | None,
    G: nx.MultiDiGraph,
    limit: int,
    smoothed_destinations: list | None = None,
) -> list[dict]:
    """Union semantic candidates with direct and accepted smoothed transitions."""
    from src.embeddings_index import build_role_text
    from src.skill_gap import transition_destinations, transition_evidence

    combined: dict[str, dict] = {
        str(candidate["id"]): dict(candidate)
        for candidate in filter_candidates_to_graph(candidates, G)
        if str(candidate.get("id", "")) != str(current_role_id or "")
    }
    order = list(combined)

    def _merge(role_id: str, transition: dict) -> None:
        if role_id in combined:
            combined[role_id]["transition"] = transition
            return
        data = G.nodes[role_id]
        combined[role_id] = {
            "id": role_id,
            "metadata": {
                "title": data.get("title", role_id),
                "source": data.get("source", "esco"),
                "type": data.get("type", "role"),
            },
            "document": build_role_text(role_id, data),
            "score": 0.0,
            "transition": transition,
        }
        order.append(role_id)

    if smoothed_destinations:
        for raw_item in smoothed_destinations[: max(0, limit)]:
            item = raw_item.to_dict() if hasattr(raw_item, "to_dict") else dict(raw_item)
            role_id = str(item.get("id", ""))
            if not role_id or role_id == current_role_id or not G.has_node(role_id):
                continue
            if item.get("evidence_type") == "direct_transition":
                transition = transition_evidence(current_role_id, role_id, G)
                if transition:
                    _merge(role_id, transition)
                continue
            if item.get("evidence_type") != "semantic_transition_backoff":
                continue
            _merge(
                role_id,
                {
                    "from_role_id": current_role_id,
                    "evidence_type": "semantic_transition_backoff",
                    "score": float(item.get("score", 0.0)),
                    "neighbour_probability": float(item.get("neighbour_probability", 0.0)),
                    "neighbour_support": int(item.get("neighbour_support", 0)),
                },
            )
    else:
        for empirical in transition_destinations(current_role_id, G, limit=limit):
            role_id = empirical["id"]
            if role_id == current_role_id or not G.has_node(role_id):
                continue
            _merge(role_id, empirical["transition"])

    return [combined[role_id] for role_id in order]


# ---------------------------------------------------------------------------
# Step 3: Reranking
# ---------------------------------------------------------------------------

def rerank_candidates(
    query: str,
    candidates: list[dict],
    settings: "Settings",
    *,
    top_n: int | None = None,
) -> list[dict]:
    """Return the top candidates by score from the configured reranker."""
    if not candidates:
        return []
    if not settings.cohere_rerank_api_key:
        raise RuntimeError(
            "[inference_pipeline] RERANK_API_KEY is not set. "
            "Add it to your .env file."
        )

    result_limit = top_n if top_n is not None else settings.rerank_top_n
    documents = [c["document"] for c in candidates]
    model = settings.cohere_rerank_model
    headers = {"Content-Type": "application/json"}
    payload = {"model": model}
    if model.casefold() == "nvidia/nemotron-3.5-rerank-8b":
        headers["Authorization"] = f"Bearer {settings.cohere_rerank_api_key}"
        payload.update(query={"text": query}, passages=[{"text": text} for text in documents], truncate="END")
        rankings_key, score_key = "rankings", "logit"
    else:
        headers["api-key"] = settings.cohere_rerank_api_key
        payload.update(query=query, documents=documents, top_n=result_limit)
        rankings_key, score_key = "results", "relevance_score"

    result = _post_json(settings.cohere_rerank_endpoint, payload, headers, timeout=60)
    try:
        ranked = sorted(
            (row for row in result[rankings_key] if 0 <= row["index"] < len(candidates)),
            key=lambda row: row[score_key],
            reverse=True,
        )
        results = []
        seen = set()
        for row in ranked:
            index = row["index"]
            if index in seen:
                continue
            seen.add(index)
            results.append({**candidates[index], "rerank_score": row[score_key]})
            if len(results) >= result_limit:
                break
        if top_n is not None:
            # Some providers return only a subset of passages. Preserve the
            # rest of the retrieved options in their original order.
            results.extend(candidate for index, candidate in enumerate(candidates) if index not in seen)
        return results[:result_limit]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("[inference_pipeline] Unexpected reranker response shape") from exc


# ---------------------------------------------------------------------------
# Step 4: Graph traversal
# ---------------------------------------------------------------------------

def traverse_graph(
    anchor_ids: list[str],
    G: nx.MultiDiGraph,
    onet_importance_threshold: float = 3.5,
    transition_limit: int = 8,
) -> list[tuple]:
    """Collect graph triples for each anchor node.

    Returns list of (src_id, relation, dst_id, edge_attrs_dict).
    """
    triples: list[tuple] = []
    seen_edges: set[tuple] = set()

    def _add(src: str, rel: str, dst: str, attrs: dict) -> None:
        key = (src, rel, dst)
        if key not in seen_edges:
            seen_edges.add(key)
            triples.append((src, rel, dst, attrs))

    for node_id in anchor_ids:
        if not G.has_node(node_id):
            continue

        node_data = G.nodes[node_id]
        source = node_data.get("source", "")

        transition_edges: list[tuple[str, dict]] = []
        for _, dst, edge_data in G.out_edges(node_id, data=True):
            rel = edge_data.get("relation", "")

            if rel == "REQUIRES":
                req_level = edge_data.get("requirement_level")
                if source == "onet":
                    try:
                        if float(req_level) < onet_importance_threshold:
                            continue
                    except (TypeError, ValueError):
                        continue
                else:
                    # ESCO: only essential skills — optional adds noise
                    if req_level not in ("essential",):
                        continue
                _add(node_id, rel, dst, dict(edge_data))

            elif rel in ("BELONGS_TO", "BROADER_THAN", "NARROWER_THAN", "SIMILAR_TO"):
                _add(node_id, rel, dst, dict(edge_data))

            elif is_training_transition(edge_data):
                transition_edges.append((str(dst), dict(edge_data)))

        transition_edges.sort(
            key=lambda item: (
                -float(item[1].get("probability", 0.0)),
                -int(item[1].get("count", 0)),
                str(G.nodes[item[0]].get("title", "")) if G.has_node(item[0]) else item[0],
                item[0],
            )
        )
        for dst, edge_data in transition_edges[: max(0, transition_limit)]:
            _add(node_id, "TRANSITIONS_TO", dst, edge_data)

        # Include inbound SIMILAR_TO edges (cross-framework alignment)
        for src, _, edge_data in G.in_edges(node_id, data=True):
            if edge_data.get("relation") == "SIMILAR_TO":
                _add(src, "SIMILAR_TO", node_id, dict(edge_data))

    return triples


# ---------------------------------------------------------------------------
# Step 5: Generation
# ---------------------------------------------------------------------------

def _build_context_block(
    anchor_ids: list[str],
    triples: list[tuple],
    G: nx.MultiDiGraph,
) -> str:
    lines: list[str] = []

    # Anchor node summaries
    lines.append("=== Anchor Roles ===")
    for nid in anchor_ids:
        if not G.has_node(nid):
            continue
        d = G.nodes[nid]
        lines.append(
            f"[{d.get('source','?').upper()}] {d.get('title', nid)} (id: {nid})"
        )
        if d.get("description"):
            lines.append(f"  Description: {d['description'][:200]}")
        if d.get("job_zone_title"):
            lines.append(f"  Preparation: {d['job_zone_title']}")
        if d.get("typical_education_level"):
            lines.append(f"  Education: {d['typical_education_level']}")
        if d.get("green_share") not in (None, ""):
            lines.append(f"  Green share: {d['green_share']}")
        if d.get("isco_group"):
            lines.append(f"  ISCO group: {d['isco_group']}")
        for flag in ("is_digital", "is_green_skill", "is_research_occupation"):
            if d.get(flag):
                lines.append(f"  Tag: {flag}")

    # Graph triples
    lines.append("\n=== Graph Triples ===")
    for src, rel, dst, attrs in triples:
        src_title = G.nodes[src].get("title", src) if G.has_node(src) else src
        dst_title = G.nodes[dst].get("title", dst) if G.has_node(dst) else dst
        extra = []
        if "requirement_level" in attrs:
            extra.append(f"level={attrs['requirement_level']}")
        if "domain" in attrs:
            extra.append(f"domain={attrs['domain']}")
        if "skill_type" in attrs:
            extra.append(f"skill_type={attrs['skill_type']}")
        if "similarity" in attrs:
            extra.append(f"similarity={attrs['similarity']:.2f}")
        if "count" in attrs and rel == "TRANSITIONS_TO":
            extra.append(f"observed_count={int(attrs['count'])}")
        if "probability" in attrs and rel == "TRANSITIONS_TO":
            extra.append(f"observed_probability={float(attrs['probability']):.4f}")
        if rel == "SEMANTIC_TRANSITION_BACKOFF":
            extra.append(f"inferred_score={float(attrs.get('score', 0.0)):.4f}")
            extra.append(f"related_source_roles={int(attrs.get('neighbour_support', 0))}")
        if rel == "PREDICTED_TRANSITION":
            extra.append(f"predicted_score={float(attrs.get('score', 0.0)):.4f}")
            extra.append(f"model={attrs.get('model', 'unknown')}")
        extra_str = f" [{', '.join(extra)}]" if extra else ""
        lines.append(f"  ({src_title}) --[{rel}]--> ({dst_title}){extra_str}")

    return "\n".join(lines)


_GENERATION_SYSTEM_PROMPT_STUDENT = """
You are a thoughtful university careers advisor. Give a clear, tailored explanation rather than a fixed-length response. Explain why the best-fit role is relevant to the student's stated interests, identify one useful skill to develop, and suggest a practical next step when the evidence supports it. Use one or two short paragraphs and bold the most relevant role.
The first role in the graph context is the leading recommendation shown first in the interface; discuss that role first and do not describe a different role as the top recommendation.
Call something a strength or existing skill only when the user explicitly states they have it; a role requirement alone is not evidence of ownership.
Graph data describes requirements and possible transitions, not the user's experience. Do not infer that the user possesses related skills from their job title or other skills. If ownership is uncertain, describe it as a requirement to explore, not an established strength. Use plain language and do not expose internal relation names, retrieval methods, raw scores, or graph query syntax.
Do not say the user's background, role, or skills "cover" other listed requirements, and do not claim the user has or lacks a specific requirement unless they explicitly said so. Present graph-derived skills as requirements of the role and learning suggestions, not facts about the user.
Prioritize occupation-specific skill gaps. Mention general language or comprehension abilities as the main gap only when they are central to the destination role or no stronger graph-supported gap exists.
Every role and skill you name MUST appear in the provided graph data.
Use exact graph labels; do not introduce abbreviations, combined labels, or umbrella terms that are absent from the graph.
Empirical transitions are population-level observations, not guarantees about an individual.
Predicted or semantic transition evidence is inferred and must never be described as a directly observed, verified, proven, or guaranteed move.
""".strip()

_GENERATION_SYSTEM_PROMPT_PROFESSIONAL = """
You are a thoughtful senior career coach. Give a clear, tailored explanation rather than a fixed-length response. Explain why the best-fit role is relevant to the user's stated background and goal, identify a meaningful skill gap, and suggest a practical next step when the evidence supports it. Use one or two short paragraphs and bold the most relevant role.
The first role in the graph context is the leading recommendation shown first in the interface; discuss that role first and do not describe a different role as the top recommendation.
Call something a strength or existing skill only when the user explicitly states they have it; a role requirement alone is not evidence of ownership.
Graph data describes requirements and possible transitions, not the user's experience. Do not infer that the user possesses related skills from their job title or other skills. If ownership is uncertain, describe it as a requirement to explore, not an established strength. Use plain language and do not expose internal relation names, retrieval methods, raw scores, or graph query syntax.
Do not say the user's background, role, or skills "cover" other listed requirements, and do not claim the user has or lacks a specific requirement unless they explicitly said so. Present graph-derived skills as requirements of the role and learning suggestions, not facts about the user.
Prioritize occupation-specific skill gaps. Mention general language or comprehension abilities as the main gap only when they are central to the destination role or no stronger graph-supported gap exists.
Every role and skill you name MUST appear in the provided graph data.
Use exact graph labels; do not introduce abbreviations, combined labels, or umbrella terms that are absent from the graph.
Treat empirical transitions as population-level evidence, never as a guaranteed outcome.
SEMANTIC_TRANSITION_BACKOFF is inferred from training transitions of semantically related source roles; never describe it as a directly observed move.
PREDICTED_TRANSITION is model-inferred missing-edge evidence; never describe it as observed population evidence.
Never describe inferred transitions as confirmed, verified, proven, or guaranteed.
""".strip()


def generate_response(
    query: str,
    anchor_ids: list[str],
    triples: list[tuple],
    G: nx.MultiDiGraph,
    settings: "Settings",
    user_type: str = "professional",
    history: list[dict] | None = None,
    exploratory: bool = False,
) -> str:
    """Generate a grounded career recommendation from graph triples."""
    system_prompt = (
        _GENERATION_SYSTEM_PROMPT_STUDENT
        if user_type == "student"
        else _GENERATION_SYSTEM_PROMPT_PROFESSIONAL
    )
    if exploratory:
        system_prompt += "\nThe user has not selected a specific destination. Present the roles as exploratory options based on their stated background and skills, not as a settled goal. Do not claim this short ranked list includes every eligible role."
    context = _build_context_block(anchor_ids, triples, G)

    # Build messages: system + prior conversation turns + final user message with graph context
    messages = [{"role": "system", "content": system_prompt}]
    if history:
        for msg in history[:-1]:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": (
        f"User query: {query}\n\n{context}\n\n"
        "Final evidence check: The graph lists job requirements, not the user's skills. "
        "Never say the user already has, lacks, covers, or has exposure to a graph skill "
        "unless the user explicitly stated that exact skill. For all other skills, "
        "say the role requires them and suggest they assess or develop them. "
        "Describe inferred transitions as suggestions, never confirmed outcomes. "
        "Use natural language and do not mention internal graph relation names or scores."
    )})

    # NVIDIA counts the model's reasoning against the same limit as the answer.
    max_tokens = 4096 if settings.chat_model in {_NVIDIA_MISTRAL_MODEL, _NVIDIA_LIGHTNING_MODEL} else 1500
    return _call_chat(messages, settings, max_tokens=max_tokens, thinking=True)


def fetch_coursera_courses(anchor_ids: list[str], G: nx.MultiDiGraph, user_type: str) -> list[dict]:
    """Fetch Coursera course recommendations as structured data."""
    try:
        from coursera_client import build_search_queries, search_course_recommendations_multi
    except ImportError:
        return []

    role_titles = []
    essential_skills = []
    for nid in anchor_ids:
        if not G.has_node(nid):
            continue
        d = G.nodes[nid]
        title = d.get("title", "")
        if title:
            role_titles.append(title)
        for _, dst, edge in G.out_edges(nid, data=True):
            if edge.get("relation") == "REQUIRES" and edge.get("requirement_level") == "essential":
                skill_title = G.nodes[dst].get("title", "") if G.has_node(dst) else ""
                if skill_title:
                    essential_skills.append(skill_title)

    if not role_titles:
        return []

    fallback = f"{'entry level ' if user_type == 'student' else ''}{role_titles[0]}"
    queries = build_search_queries(role_titles[0], essential_skills[:5], fallback)

    try:
        raw_courses = search_course_recommendations_multi(queries, limit=5, timeout=15)
    except Exception:
        return []

    # Normalize to frontend schema
    courses = []
    for c in (raw_courses or []):
        partners = c.get("partner_names") or []
        courses.append({
            "title": c.get("title", ""),
            "description": c.get("description") or c.get("tagline", ""),
            "url": c.get("canonical_url", ""),
            "provider": partners[0] if partners else "",
            "estimated_workload": c.get("estimated_workload", ""),
            "content_type": c.get("content_type", "course"),
            "skills": [],
        })
    return courses


# ---------------------------------------------------------------------------
# Explore data builder (partial context — separate skills + roles visuals)
# ---------------------------------------------------------------------------

def _build_explore_data(anchor_ids: list[str], triples: list[tuple], G: nx.MultiDiGraph) -> dict:
    """Build separate roles list and skills list for the explore panels shown
    when the user only provided partial context (e.g. degree only).

    Returns:
        {
            "roles":  [{"id", "title", "source", "description", "prep"}, ...],
            "skills": [{"id", "title", "type"}, ...]   # deduplicated across all anchors
        }
    """
    roles = []
    seen_skill_ids: dict[str, dict] = {}
    seen_role_ids = set()

    for nid in anchor_ids:
        if not G.has_node(nid):
            continue
        d = G.nodes[nid]
        roles.append({
            "id": nid,
            "title": d.get("title", nid),
            "source": d.get("source", ""),
            "description": (d.get("description") or "")[:120],
            "prep": d.get("job_zone_title") or d.get("typical_education_level") or "",
        })
        seen_role_ids.add(nid)

    for src, rel, dst, attrs in triples:
        if rel != "REQUIRES" or src not in seen_role_ids:
            continue
        if not G.has_node(dst):
            continue
        req = attrs.get("requirement_level")
        # ESCO: essential only; ONET: numeric (already filtered by threshold in traverse_graph)
        if req not in ("essential",) and not isinstance(req, (int, float)):
            continue
        if dst not in seen_skill_ids:
            d = G.nodes[dst]
            raw_title = d.get("title", dst)
            seen_skill_ids[dst] = {
                "id": dst,
                "title": raw_title[:38] + "…" if len(raw_title) > 38 else raw_title,
                "type": d.get("skill_type") or d.get("type") or "skill",
                "count": 0,
            }
        seen_skill_ids[dst]["count"] += 1

    # Sort skills by how many roles require them (most common first), cap at 20
    skills = sorted(seen_skill_ids.values(), key=lambda s: s["count"], reverse=True)[:20]
    for sk in skills:
        sk.pop("count", None)

    return {"roles": roles, "skills": skills}


# ---------------------------------------------------------------------------
# Path data builder (for frontend linear career path visual)
# ---------------------------------------------------------------------------

def _build_path_data(
    anchor_ids: list[str],
    triples: list[tuple],
    G: nx.MultiDiGraph,
    ranked_candidates: list[dict] | None = None,
) -> dict:
    """Build a flat structure for the frontend linear path component.

    Returns:
        {
            "roles": [{"id", "title", "source", "description", "prep"}, ...],
            "skills": [{"id", "title", "type", "roles": [role_id, ...]}, ...],
            "similar_pairs": [[role_id_a, role_id_b], ...]
        }
    """
    candidate_by_id = {
        str(candidate["id"]): candidate for candidate in (ranked_candidates or [])
    }
    roles = []
    seen_role_ids = []
    for nid in anchor_ids:
        if not G.has_node(nid):
            continue
        d = G.nodes[nid]
        candidate = candidate_by_id.get(nid, {})
        skill_gap = candidate.get("skill_gap") or {}

        def _display_items(items: list[dict]) -> list[dict]:
            displayed = []
            for item in items:
                title = str(item.get("title", item.get("id", "")))
                displayed.append(
                    {
                        "id": item.get("id", ""),
                        "title": title[:38] + "…" if len(title) > 38 else title,
                    }
                )
            return displayed

        roles.append({
            "id": nid,
            "title": d.get("title", nid),
            "source": d.get("source", ""),
            "description": (d.get("description") or "")[:150],
            "prep": d.get("job_zone_title") or d.get("typical_education_level") or "",
            "accessibility": skill_gap.get("accessibility"),
            "gap": skill_gap.get("gap"),
            "gap_evidence": skill_gap.get("gap_evidence", "not_calculated"),
            "required_skill_count": int(skill_gap.get("required_skill_count", 0)),
            "have_count": int(skill_gap.get("have_count", 0)),
            "need_count": int(skill_gap.get("need_count", 0)),
            "have": _display_items(skill_gap.get("have", [])),
            "need": _display_items(skill_gap.get("need", [])),
            "transition": candidate.get("transition"),
            "semantic_score": candidate.get("semantic_score"),
            "retrieval_sources": candidate.get("retrieval_sources", []),
        })
        seen_role_ids.append(nid)

    # Collect top-5 skills per role (essential / high importance)
    skill_map: dict[str, dict] = {}
    for src, rel, dst, attrs in triples:
        if rel != "REQUIRES" or src not in seen_role_ids:
            continue
        if not G.has_node(dst):
            continue
        req = attrs.get("requirement_level")
        # ESCO: essential only; ONET: numeric (already threshold-filtered in traverse_graph)
        if req not in ("essential",) and not isinstance(req, (int, float)):
            continue
        if dst not in skill_map:
            d = G.nodes[dst]
            raw_title = d.get("title", dst)
            skill_map[dst] = {
                "id": dst,
                "title": raw_title[:38] + "…" if len(raw_title) > 38 else raw_title,
                "type": d.get("skill_type") or d.get("type") or "skill",
                "roles": [],
            }
        if src not in skill_map[dst]["roles"]:
            skill_map[dst]["roles"].append(src)

    # Cap at 5 skills per role, picking those linked to most roles first
    skills_sorted = sorted(skill_map.values(), key=lambda s: len(s["roles"]), reverse=True)
    role_skill_count: dict[str, int] = {rid: 0 for rid in seen_role_ids}
    selected_skills = []
    for sk in skills_sorted:
        include = False
        for rid in sk["roles"]:
            if role_skill_count.get(rid, 0) < 5:
                role_skill_count[rid] = role_skill_count.get(rid, 0) + 1
                include = True
        if include:
            selected_skills.append(sk)

    # SIMILAR_TO pairs between anchor roles
    similar_pairs = []
    seen_pairs: set[frozenset] = set()
    for src, rel, dst, _ in triples:
        if rel == "SIMILAR_TO" and src in seen_role_ids and dst in seen_role_ids:
            pair = frozenset([src, dst])
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                similar_pairs.append([src, dst])

    return {
        "roles": roles,
        "skills": selected_skills,
        "similar_pairs": similar_pairs,
        "ordering": "accessibility_then_transition_then_semantic",
    }


def build_exploration_response(anchor_ids: list[str], candidates: list[dict], G: nx.MultiDiGraph) -> dict:
    """Return the retrieved options without inventing a goal or transition."""
    path = _build_path_data(anchor_ids, [], G, ranked_candidates=candidates)
    path["ordering"] = "retrieval_relevance"
    roles = path["roles"]
    if not roles:
        message = "I couldn't find matching roles in the career graph. Could you share another skill or area of interest?"
    else:
        examples = ", ".join(f"**{role['title']}**" for role in roles[:3])
        message = (f"Based on the background and skills you shared, here are {len(roles)} roles to explore, "
                   f"including {examples}. These are ranked starting points from the career graph, "
                   "not a complete list of every possible career. Choose any that interest you and we can look at the skills and next steps together.")
    return {"message": message, "path": path}


def ensure_focused_candidate(candidates: list[dict], all_candidates: list[dict], focus_role_id: str | None, G: nx.MultiDiGraph, limit: int) -> list[dict]:
    """Keep a user-selected graph role available even if reranking omitted it."""
    if not focus_role_id or not G.has_node(focus_role_id):
        return candidates
    if any(str(item.get("id")) == focus_role_id for item in candidates):
        return candidates
    selected = next((item for item in all_candidates if str(item.get("id")) == focus_role_id), None)
    if selected is None:
        from src.hybrid_retrieval import _role_candidate
        selected = _role_candidate(focus_role_id, G, source="user_selected", retrieval_sources=["user_selected"])
    return [selected, *candidates[:max(0, limit - 1)]]


# ---------------------------------------------------------------------------
# Top-level entry point
# ---------------------------------------------------------------------------

def run_query(
    query: str,
    G: nx.MultiDiGraph,
    collection,
    settings: "Settings",
    history: list[dict] | None = None,
    transition_smoother=None,
    link_prediction_runtime=None,
    sequential_runtime=None,
) -> dict:
    """Orchestrate the full GraphRAG inference loop.

    Returns a dict: {"message": str, "courses": list[dict]}
    """
    # 1. Intent routing
    try:
        intent = route_intent(query, settings, history=history)
    except RuntimeError:
        intent = _clarification_intent("I'm having trouble understanding your request right now. Please try again shortly.")

    intent = apply_explicit_role_focus(intent, query, G, settings=settings, history=history)
    if not intent.get("has_context", False):
        return {"message": intent.get("followup_questions") or _clarification_intent()["followup_questions"],
                "courses": [], "path": {}, "explore": {}, "evidence": {}}

    user_type = intent.get("user_type", "professional")
    if user_type not in ("student", "professional"):
        user_type = "professional"

    from src.skill_gap import rank_roles_by_gap, resolve_current_role, resolve_user_skills

    user_texts = _user_authored_texts(query, history)
    router_skills = intent.get("skills", [])
    if isinstance(router_skills, str):
        router_skills = [router_skills]
    elif not isinstance(router_skills, list):
        router_skills = []
    try:
        skill_evidence = resolve_user_skills(router_skills, user_texts, G)
        current_role_id = None
        if user_type == "professional":
            current_role_id = resolve_current_role(str(intent.get("current_role", "")), G)
    except Exception as exc:
        print(f"[inference_pipeline] Skill/role evidence extraction failed (continuing): {exc}")
        skill_evidence = {
            "skill_ids": set(),
            "matched": [],
            "unmatched": list(router_skills),
            "excluded": [],
        }
        current_role_id = None

    from src.career_history import resolve_career_history
    history_role_ids = resolve_career_history(
        intent.get("career_history", []), current_role_id, G
    )

    public_evidence = {
        "current_role": (
            {
                "id": current_role_id,
                "title": G.nodes[current_role_id].get("title", current_role_id),
            }
            if current_role_id and G.has_node(current_role_id)
            else None
        ),
        "matched_skills": [
            {
                "phrase": item["phrase"],
                "id": item["id"],
                "title": item["title"],
            }
            for item in skill_evidence["matched"]
        ],
        "unmatched_skills": skill_evidence["unmatched"],
        "excluded_non_owned_skills": skill_evidence.get("excluded", []),
        "resolved_career_history": [
            {"id": role_id, "title": G.nodes[role_id].get("title", role_id)}
            for role_id in history_role_ids
            if G.has_node(role_id)
        ],
    }

    # 2. Hybrid retrieval (always run — even for partial context)
    from src.hybrid_retrieval import hybrid_retrieve

    search_query = _retrieval_query(query, history)
    candidates = hybrid_retrieve(
        search_query,
        collection,
        skill_evidence["skill_ids"],
        current_role_id,
        G,
        settings,
        transition_smoother=transition_smoother,
        link_prediction_runtime=link_prediction_runtime,
        sequential_runtime=sequential_runtime,
        history_role_ids=history_role_ids,
    )

    if not candidates and not intent.get("focus_role_id"):
        return {"message": "No matching roles were found in the knowledge base for your query.", "courses": [], "path": {}, "explore": {}, "evidence": public_evidence}

    # 3. Reranking
    try:
        if intent.get("open_to_exploration") is True:
            top_candidates = rerank_candidates(search_query, candidates, settings, top_n=len(candidates))
        else:
            top_candidates = rerank_candidates(search_query, candidates, settings)
    except RuntimeError as exc:
        print(f"[inference_pipeline] Reranking failed (using top retrieval results): {exc}")
        top_candidates = candidates if intent.get("open_to_exploration") is True else candidates[: settings.rerank_top_n]

    focus_role_id = intent.get("focus_role_id")
    top_candidates = ensure_focused_candidate(top_candidates, candidates, focus_role_id, G, settings.rerank_top_n)

    retrieval_order = {str(candidate["id"]): index for index, candidate in enumerate(top_candidates)}
    top_candidates = rank_roles_by_gap(
        skill_evidence["skill_ids"],
        top_candidates,
        G,
        current_role_id=current_role_id,
        onet_importance_threshold=settings.onet_importance_threshold,
    )
    if intent.get("open_to_exploration") is True:
        top_candidates.sort(key=lambda candidate: retrieval_order[str(candidate["id"])])
    elif focus_role_id:
        top_candidates.sort(key=lambda candidate: str(candidate["id"]) != focus_role_id)

    anchor_ids = [c["id"] for c in top_candidates]

    if intent.get("open_to_exploration") is True:
        options = build_exploration_response(anchor_ids, top_candidates, G)
        return {**options, "courses": [], "explore": {}, "evidence": public_evidence}

    # 4. Graph traversal
    try:
        triples = traverse_graph(
            anchor_ids,
            G,
            settings.onet_importance_threshold,
            transition_limit=settings.transition_traversal_limit,
        )
        seen_transition_triples = {
            (source, target)
            for source, relation, target, _ in triples
            if relation == "TRANSITIONS_TO"
        }
        for candidate in top_candidates:
            transition = candidate.get("transition")
            if not transition or not current_role_id:
                continue
            evidence_type = transition.get("evidence_type", "direct_transition")
            relation = {
                "semantic_transition_backoff": "SEMANTIC_TRANSITION_BACKOFF",
                "predicted_transition": "PREDICTED_TRANSITION",
            }.get(evidence_type, "TRANSITIONS_TO")
            key = (current_role_id, candidate["id"])
            if relation == "TRANSITIONS_TO" and key in seen_transition_triples:
                continue
            triples.append(
                (
                    current_role_id,
                    relation,
                    candidate["id"],
                    {
                        "relation": relation,
                        "source": (
                            "embedding_smoothing"
                            if relation == "SEMANTIC_TRANSITION_BACKOFF"
                            else "link_prediction"
                            if relation == "PREDICTED_TRANSITION"
                            else "karrierewege"
                        ),
                        **transition,
                    },
                )
            )
            if relation == "TRANSITIONS_TO":
                seen_transition_triples.add(key)
    except Exception as exc:
        return {"message": f"Graph traversal failed: {exc}", "courses": [], "path": {}, "explore": {}, "evidence": public_evidence}

    # --- Partial context: show explore visuals + ask follow-up, skip full generation ---
    if not intent.get("has_context", True):
        msg = intent.get("followup_questions", "Could you tell me more about your background and goals?")
        explore_data = _build_explore_data(anchor_ids, triples, G)
        return {"message": msg, "courses": [], "path": {}, "explore": explore_data, "evidence": public_evidence}

    if not triples:
        return {
            "message": "I found some matching roles but could not retrieve supporting details from the knowledge graph.",
            "courses": [], "path": {}, "explore": {}, "evidence": public_evidence,
        }

    # 5. Generation
    try:
        response = generate_response(query, anchor_ids, triples, G, settings, user_type, history=history, exploratory=intent.get("open_to_exploration") is True)
    except RuntimeError as exc:
        return {"message": f"I encountered an error generating a response: {exc}", "courses": [], "path": {}, "explore": {}, "evidence": public_evidence}

    # 6. Coursera recommendations (structured data, separate from message)
    courses = fetch_coursera_courses(anchor_ids, G, user_type)

    # 7. Build linear path data for frontend visual
    path_data = _build_path_data(anchor_ids, triples, G, ranked_candidates=top_candidates)

    # 7b. Compute Transition Effort Scores for each role in the path
    try:
        from src.transition_effort import transition_effort_score, get_idf_map
        from src.tes_calibration import load_calibration

        roles = path_data.get("roles", [])
        # Fall back to first recommended role as synthetic source when current role is unknown
        # (covers student users and professionals whose role title could not be resolved).
        effective_source_id = current_role_id
        effort_source_label = "from_current_role"
        if not effective_source_id and len(roles) >= 2 and not intent.get("open_to_exploration"):
            effective_source_id = roles[0]["id"]
            effort_source_label = "relative"

        if effective_source_id and roles:
            idf_map = get_idf_map(G)
            calibration = load_calibration(settings.effort_calibration_path)
            owned = skill_evidence.get("skill_ids", set())
            for role_entry in roles:
                target_id = role_entry["id"]
                if target_id == effective_source_id:
                    continue
                try:
                    effort = transition_effort_score(
                        effective_source_id, target_id,
                        owned, G, idf_map, None,
                        transition_smoother,
                        settings.onet_importance_threshold,
                        calibration,
                    )
                    role_entry["effort_score"] = round(effort.score, 4)
                    role_entry["effort_band"] = effort.band
                    role_entry["effort_source"] = effort_source_label
                    role_entry["estimated_weeks_min"] = effort.estimated_weeks_min
                    role_entry["estimated_weeks_max"] = effort.estimated_weeks_max
                    role_entry["estimated_weeks_basis"] = "heuristic"
                    role_entry["effort_calibration"] = effort.calibration.to_dict()
                except Exception as exc:
                    print(f"[inference_pipeline] Effort for {target_id}: {exc}")
    except Exception as exc:
        print(f"[inference_pipeline] Effort scoring failed (non-critical): {exc}")

    # 7c. Faithfulness verification
    faithfulness_result = None
    try:
        from src.faithfulness import compute_faithfulness
        faithfulness_result = compute_faithfulness(response, anchor_ids, G)
    except Exception as exc:
        print(f"[inference_pipeline] Faithfulness check failed (non-critical): {exc}")

    # 7d. Explanation chains
    explanations = []
    try:
        from src.explainability import explain_career_path
        if current_role_id and path_data.get("roles"):
            explanations = explain_career_path(
                path_data["roles"], current_role_id, skill_evidence["skill_ids"], G
            )
    except Exception as exc:
        print(f"[inference_pipeline] Explanation generation failed (non-critical): {exc}")

    return {
        "message": response,
        "courses": courses,
        "path": path_data,
        "explore": {},
        "evidence": public_evidence,
        "faithfulness": faithfulness_result.to_dict() if faithfulness_result else None,
        "explanations": explanations,
    }
