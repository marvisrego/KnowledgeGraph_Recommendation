"""Ranking node for reranking and skill-gap ordering."""

from __future__ import annotations

import time
from typing import Any

from agents.state import CareerAgentState


def ranking_node(state: CareerAgentState, *, settings, G, **kwargs) -> dict[str, Any]:
    """Rerank candidates, then sort by skill-gap accessibility."""
    from src.inference_pipeline import rerank_candidates, ensure_focused_candidate
    from src.skill_gap import rank_roles_by_gap

    t0 = time.time()
    query = state.get("retrieval_query") or state["query"]
    candidates = state.get("candidates", [])
    skill_evidence = state.get("skill_evidence", {})
    current_role_id = state.get("current_role_id")

    if not candidates and not state.get("intent", {}).get("focus_role_id"):
        return {"ranked_candidates": [], "anchor_ids": []}

    try:
        if state.get("intent", {}).get("open_to_exploration") is True:
            top_candidates = rerank_candidates(query, candidates, settings, top_n=len(candidates))
        else:
            top_candidates = rerank_candidates(query, candidates, settings)
    except RuntimeError:
        top_candidates = candidates if state.get("intent", {}).get("open_to_exploration") is True else candidates[: settings.rerank_top_n]

    focus_role_id = state.get("intent", {}).get("focus_role_id")
    top_candidates = ensure_focused_candidate(top_candidates, candidates, focus_role_id, G, settings.rerank_top_n)

    retrieval_order = {str(candidate["id"]): index for index, candidate in enumerate(top_candidates)}
    top_candidates = rank_roles_by_gap(
        skill_evidence.get("skill_ids", set()),
        top_candidates,
        G,
        current_role_id=current_role_id,
        onet_importance_threshold=settings.onet_importance_threshold,
    )
    if state.get("intent", {}).get("open_to_exploration") is True:
        top_candidates.sort(key=lambda candidate: retrieval_order[str(candidate["id"])])
    elif focus_role_id:
        top_candidates.sort(key=lambda candidate: str(candidate["id"]) != focus_role_id)

    anchor_ids = [c["id"] for c in top_candidates]

    return {
        "ranked_candidates": top_candidates,
        "anchor_ids": anchor_ids,
        "metadata": {**state.get("metadata", {}), "ranking_ms": int((time.time() - t0) * 1000)},
    }
