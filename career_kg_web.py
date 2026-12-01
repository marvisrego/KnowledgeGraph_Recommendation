from __future__ import annotations

import sys
import threading
import os
from pathlib import Path
from typing import Any
from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

# Ensure project root is on sys.path when run directly.
sys.path.insert(0, str(Path(__file__).parent))

from config import Settings
from src.neo4j_store import load_graph_from_neo4j
from src.qdrant_store import load_qdrant_collection
from src.inference_pipeline import run_query
from src.transition_embedding import RuntimeTransitionSmoother, SmoothingConfig
from src.transition_policy import is_training_transition
from src.hybrid_retrieval import build_link_prediction_runtime
from src.sequential_ranking import build_sequential_ranking_runtime


def create_app():
    _react_dist = Path(__file__).resolve().parent / "public_react"
    app = FastAPI(title="Career Intelligence API")
    jsonify = lambda value: value

    settings = Settings.from_env(Path(__file__).resolve().parent)

    # --- Lazy-load the Aura graph snapshot and Qdrant adapter (once per process) ---
    _cache: dict[str, Any] = {
        "graph": None,
        "collection": None,
        "error": None,
        "loading": False,
        "started": False,
        "ready": False,
        "phase": "Connecting to the knowledge graph",
        "transition_edges": 0,
        "transition_smoother": None,
        "transition_smoother_attempted": False,
        "transition_smoother_error": None,
        "link_prediction_runtime": None,
        "link_prediction_attempted": False,
        "link_prediction_error": None,
        "sequential_ranking_runtime": None,
        "sequential_ranking_attempted": False,
        "sequential_ranking_error": None,
    }
    _resource_lock = threading.Lock()
    _initialization_done = threading.Event()
    _smoother_lock = threading.Lock()
    _link_prediction_lock = threading.Lock()
    _sequential_ranking_lock = threading.Lock()

    def _load_resources() -> tuple:
        _start_loading()
        # Vercel may suspend a function after its response. Keep the invocation
        # active until this instance's initialization completes instead of
        # relying on an unowned background thread between requests.
        if os.getenv("VERCEL"):
            _initialization_done.wait(timeout=240)
        return _cache["graph"], _cache["collection"]

    def _load_transition_smoother(G, collection):
        if not settings.transition_smoothing_enabled or G is None or collection is None:
            return None
        if _cache["transition_smoother_attempted"]:
            return _cache["transition_smoother"]
        with _smoother_lock:
            if _cache["transition_smoother_attempted"]:
                return _cache["transition_smoother"]
            try:
                config = SmoothingConfig(
                    neighbours=settings.transition_smoothing_neighbours,
                    direct_weight=settings.transition_smoothing_direct_weight,
                    temperature=settings.transition_smoothing_temperature,
                    prior_strength=settings.transition_smoothing_prior_strength,
                )
                _cache["transition_smoother"] = RuntimeTransitionSmoother(
                    G,
                    collection,
                    config,
                )
            except Exception as exc:
                _cache["transition_smoother_error"] = str(exc)
                print(f"[career_kg_web] Transition smoothing unavailable: {exc}")
            finally:
                _cache["transition_smoother_attempted"] = True
        return _cache["transition_smoother"]

    def _load_link_prediction_runtime(G, collection):
        if not settings.link_prediction_enabled or G is None or collection is None:
            return None
        if _cache["link_prediction_attempted"]:
            return _cache["link_prediction_runtime"]
        with _link_prediction_lock:
            if _cache["link_prediction_attempted"]:
                return _cache["link_prediction_runtime"]
            try:
                _cache["link_prediction_runtime"] = build_link_prediction_runtime(
                    settings.link_prediction_model_path,
                    G,
                    collection,
                )
            except Exception as exc:
                _cache["link_prediction_error"] = str(exc)
                print(f"[career_kg_web] Link prediction unavailable: {exc}")
            finally:
                _cache["link_prediction_attempted"] = True
        return _cache["link_prediction_runtime"]

    def _load_sequential_ranking_runtime():
        if not settings.sequential_ranking_enabled:
            return None
        if _cache["sequential_ranking_attempted"]:
            return _cache["sequential_ranking_runtime"]
        with _sequential_ranking_lock:
            if _cache["sequential_ranking_attempted"]:
                return _cache["sequential_ranking_runtime"]
            try:
                _cache["sequential_ranking_runtime"] = build_sequential_ranking_runtime(
                    settings.sequential_ranking_artifact_path
                )
            except Exception as exc:
                _cache["sequential_ranking_error"] = str(exc)
                print(f"[career_kg_web] Sequential ranking unavailable: {exc}")
            finally:
                _cache["sequential_ranking_attempted"] = True
        return _cache["sequential_ranking_runtime"]

    def _initialize_resources():
        try:
            _cache["phase"] = "Loading the knowledge graph"
            G = _cache["graph"]
            if G is None:
                G = load_graph_from_neo4j(settings)
            _cache["transition_edges"] = sum(
                1 for _, _, data in G.edges(data=True) if is_training_transition(data)
            )
            _cache["graph"] = G
            _cache["phase"] = "Connecting to role vectors"
            collection = _cache["collection"]
            if collection is None:
                collection = load_qdrant_collection(settings)
            _cache["collection"] = collection
            _cache["phase"] = "Preparing recommendations"
            _load_transition_smoother(G, collection)
            _load_link_prediction_runtime(G, collection)
            _load_sequential_ranking_runtime()
            _cache["ready"] = True
            _cache["phase"] = "Ready"
        except Exception as exc:
            _cache["error"] = str(exc)
            _cache["phase"] = "Could not initialize the application"
            print(f"[career_kg_web] Initialization failed: {exc}", flush=True)
        finally:
            _cache["loading"] = False
            _initialization_done.set()

    def _start_loading(*, retry=False):
        with _resource_lock:
            if _cache["loading"] or (_cache["started"] and not retry):
                return
            if _cache["ready"]:
                return
            _initialization_done.clear()
            _cache.update(started=True, loading=True, error=None)
            threading.Thread(target=_initialize_resources, daemon=True, name="career-initialization").start()

    @app.post("/api/retry")
    def retry_initialization():
        _start_loading(retry=True)
        if os.getenv("VERCEL"):
            _initialization_done.wait(timeout=240)
        return {"loading": _cache["loading"], "ready": _cache["ready"]}

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/graph")
    def graph_view():
        return FileResponse(Path(__file__).resolve().parent / "templates" / "graph.html")

    @app.get("/api/graph-data")
    def graph_data():
        G, _ = _load_resources()
        if G is None:
            return JSONResponse({"error": _cache["error"] or "The knowledge graph is still loading.", "loading": _cache["loading"]}, status_code=503)

        # Sample the top-degree roles from each source
        onet_roles = sorted(
            [n for n, d in G.nodes(data=True) if d.get("type") == "role" and d.get("source") == "onet"],
            key=lambda n: G.degree(n), reverse=True
        )[:60]
        esco_roles = sorted(
            [n for n, d in G.nodes(data=True) if d.get("type") == "role" and d.get("source") == "esco"],
            key=lambda n: G.degree(n), reverse=True
        )[:60]
        sampled_roles = set(onet_roles + esco_roles)

        cy_nodes, cy_edges = [], []
        seen_nodes, seen_edges, skill_nodes = set(), set(), set()

        def _add_node(nid):
            if nid in seen_nodes:
                return
            seen_nodes.add(nid)
            d = G.nodes[nid]
            cy_nodes.append({"data": {
                "id": nid,
                "label": (d.get("title") or nid)[:45],
                "type": d.get("type", "unknown"),
                "source": d.get("source", ""),
                "job_zone": d.get("job_zone_title", ""),
                "description": (d.get("description") or "")[:120],
            }})

        def _add_edge(src, dst, attrs):
            relation = attrs.get("relation", "EDGE")
            eid = f"{src}__{relation}__{dst}"
            if eid in seen_edges:
                return
            seen_edges.add(eid)
            cy_edges.append({"data": {
                "id": eid, "source": src, "target": dst,
                **attrs,
            }})

        for nid in sampled_roles:
            _add_node(nid)

        # SIMILAR_TO edges between sampled roles
        for src in sampled_roles:
            for _, dst, ed in G.out_edges(src, data=True):
                if ed.get("relation") == "SIMILAR_TO" and dst in sampled_roles:
                    _add_edge(src, dst, {"relation": "SIMILAR_TO", "similarity": round(ed.get("similarity", 0), 2)})

        # Strongest empirical transitions between sampled roles, globally capped.
        transition_edges = []
        for src in sampled_roles:
            for _, dst, ed in G.out_edges(src, data=True):
                if is_training_transition(ed) and dst in sampled_roles:
                    transition_edges.append((src, dst, ed))
        transition_edges.sort(
            key=lambda item: (
                -float(item[2].get("probability", 0.0)),
                -int(item[2].get("count", 0)),
                str(item[0]),
                str(item[1]),
            )
        )
        for src, dst, ed in transition_edges[:120]:
            _add_edge(src, dst, {
                "relation": "TRANSITIONS_TO",
                "count": int(ed.get("count", 0)),
                "probability": round(float(ed.get("probability", 0.0)), 4),
            })

        # Top-4 essential REQUIRES edges per role, skill nodes capped at 160
        for nid in sampled_roles:
            essential = [(dst, ed) for _, dst, ed in G.out_edges(nid, data=True)
                         if ed.get("relation") == "REQUIRES"
                         and ed.get("requirement_level") == "essential"
                         and G.has_node(dst)][:4]
            for dst, ed in essential:
                if len(skill_nodes) >= 160 and dst not in skill_nodes:
                    continue
                skill_nodes.add(dst)
                _add_node(dst)
                _add_edge(nid, dst, {"relation": "REQUIRES"})

        return jsonify({
            "nodes": cy_nodes,
            "edges": cy_edges,
            "stats": {
                "total_nodes": G.number_of_nodes(),
                "total_edges": G.number_of_edges(),
                "shown_nodes": len(cy_nodes),
                "shown_edges": len(cy_edges),
            },
        })

    @app.get("/api/status")
    def status():
        G, collection = _load_resources()
        transition_smoother = _cache["transition_smoother"]
        link_prediction_runtime = _cache["link_prediction_runtime"]
        sequential_ranking_runtime = _cache["sequential_ranking_runtime"]
        return jsonify(
            {
                "ready": _cache["ready"],
                "loading": _cache["loading"],
                "phase": _cache["phase"],
                "graph_loaded": G is not None,
                "qdrant_loaded": collection is not None,
                "graph_nodes": G.number_of_nodes() if G else 0,
                "graph_edges": G.number_of_edges() if G else 0,
                "transition_edges": _cache["transition_edges"],
                "transition_smoothing_enabled": settings.transition_smoothing_enabled,
                "transition_smoothing_loaded": transition_smoother is not None,
                "transition_smoothing_error": _cache["transition_smoother_error"],
                "link_prediction_enabled": settings.link_prediction_enabled,
                "link_prediction_loaded": link_prediction_runtime is not None,
                "link_prediction_error": _cache["link_prediction_error"],
                "link_prediction_diagnostics": (
                    link_prediction_runtime.diagnostics()
                    if link_prediction_runtime is not None
                    else None
                ),
                "sequential_ranking_enabled": settings.sequential_ranking_enabled,
                "sequential_ranking_loaded": sequential_ranking_runtime is not None,
                "sequential_ranking_error": _cache["sequential_ranking_error"],
                "sequential_ranking_diagnostics": (
                    sequential_ranking_runtime.diagnostics()
                    if sequential_ranking_runtime is not None
                    else None
                ),
                "chat_model": settings.chat_model,
                "embed_model": settings.embed_model,
                "rerank_model": settings.cohere_rerank_model,
                "error": _cache.get("error"),
            }
        )

    @app.post("/api/chat")
    def chat(payload: dict = Body(default={})):
        messages = payload.get("messages") or []

        if not messages:
            return JSONResponse({"status": "error", "message": "Please enter a question."}, status_code=400)

        # Extract the last user message as the active query
        user_turns = [m for m in messages if m.get("role") == "user"]
        if not user_turns:
            return JSONResponse({"status": "error", "message": "No user message found."}, status_code=400)
        query = user_turns[-1].get("content", "").strip()

        G, collection = _load_resources()
        if not _cache["ready"]:
            return JSONResponse(
                {
                    "status": "error",
                    "message": (
                        "The career advisor is still loading. Please try again shortly."
                        if _cache["loading"] else
                        "The career advisor could not start. Please retry the connection."
                    ),
                }, status_code=503
            )

        try:
            transition_smoother = _load_transition_smoother(G, collection)
            link_prediction_runtime = _load_link_prediction_runtime(G, collection)
            sequential_ranking_runtime = _load_sequential_ranking_runtime()

            if settings.use_langgraph:
                from agents.graph import run_career_workflow
                result = run_career_workflow(
                    query,
                    messages,
                    settings,
                    G,
                    collection,
                    transition_smoother,
                    link_prediction_runtime,
                    sequential_ranking_runtime,
                )
            else:
                result = run_query(
                    query,
                    G,
                    collection,
                    settings,
                    history=messages,
                    transition_smoother=transition_smoother,
                    link_prediction_runtime=link_prediction_runtime,
                    sequential_runtime=sequential_ranking_runtime,
                )
            return jsonify({
                "status": "ok",
                "message": result["message"],
                "courses": result.get("courses", []),
                "path": result.get("path", {}),
                "explore": result.get("explore", {}),
                "evidence": result.get("evidence", {}),
                "faithfulness": result.get("faithfulness"),
                "explanations": result.get("explanations", []),
                "skill_gap_analysis": result.get("skill_gap_analysis", []),
                "learning_plan": result.get("learning_plan", []),
                "metadata": result.get("metadata"),
            })
        except Exception as exc:
            return JSONResponse({"status": "error", "message": str(exc)}, status_code=500)

    # Keep API routes ahead of the SPA fallback and serve assets with conditional caching.
    static = StaticFiles(directory=str(_react_dist), check_dir=False)

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    async def frontend(path: str, request: Request):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status_code=404)
        if path and path != "index.html":
            try:
                return await static.get_response(path, request.scope)
            except StarletteHTTPException as exc:
                if exc.status_code != 404 or path.startswith("assets/"):
                    raise
        index = _react_dist / "index.html"
        if not index.is_file():
            return JSONResponse({"error": "Frontend build is missing. Run `npm run build` in frontend/."}, status_code=503)
        content = index.read_bytes() if request.method == "GET" else b""
        return Response(content, media_type="text/html", headers={"Cache-Control": "no-store"})

    return app


def main() -> int:
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8001)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
