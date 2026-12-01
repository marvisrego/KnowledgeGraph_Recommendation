"""
Central configuration.  All settings are read from environment variables
or a .env file in the project root.  No secrets are hardcoded here.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(root: Path) -> None:
    """Minimal .env loader — sets vars that are not already in os.environ."""
    env_path = root / ".env"
    if not env_path.exists():
        return
    with env_path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val


@dataclass
class Settings:
    # --- Chat model ---
    chat_model_api_key: str | None
    chat_model_endpoint: str          # full Responses or Chat Completions URL
    chat_model: str                   # model name sent in the request body

    # --- Embedding model ---
    embed_model_api_key: str | None
    embed_model_endpoint: str         # base URL or full embeddings URL
    embed_model: str

    # --- Reranker (legacy field names) ---
    cohere_rerank_api_key: str | None
    cohere_rerank_endpoint: str
    cohere_rerank_model: str

    # --- Cloud persistence ---
    kg_uri: str | None
    kg_user: str | None
    kg_pass: str | None
    kg_id: str | None
    neo4j_database: str | None
    vector_endpoint: str | None
    vector_pass: str | None
    qdrant_collection: str
    neo4j_batch_size: int
    qdrant_batch_size: int

    # --- File paths ---
    onet_dir: Path
    esco_dir: Path
    karrierewege_dir: Path
    graph_path: Path
    chroma_dir: Path
    karrierewege_report_path: Path

    # --- Tuning ---
    embed_batch_size: int
    similarity_threshold: float
    retrieval_top_k: int
    rerank_top_n: int
    onet_importance_threshold: float
    transition_min_count: int
    transition_chunk_size: int
    transition_candidate_limit: int
    transition_traversal_limit: int
    transition_smoothing_enabled: bool
    transition_smoothing_neighbours: int
    transition_smoothing_direct_weight: float
    transition_smoothing_temperature: float
    transition_smoothing_prior_strength: float | None
    karrierewege_max_invalid_row_ratio: float

    # --- Transition Effort Score ---
    effort_weight_skill_gap: float
    effort_weight_domain: float
    effort_weight_empirical: float
    effort_weight_transferability: float
    effort_calibration_path: Path

    # --- Link Prediction ---
    link_prediction_enabled: bool
    link_prediction_model_path: Path

    # --- Offline-trained sequential transition ranking ---
    sequential_ranking_enabled: bool
    sequential_ranking_artifact_path: Path

    # --- Agent orchestration ---
    use_langgraph: bool

    @classmethod
    def from_env(cls, root: Path | None = None) -> "Settings":
        if root is None:
            root = Path(__file__).parent
        _load_dotenv(root)

        def _path(key: str, default: str) -> Path:
            return root / os.getenv(key, default)

        def _bool(key: str, default: bool) -> bool:
            value = os.getenv(key)
            if value is None:
                return default
            return value.strip().casefold() in {"1", "true", "yes", "on"}

        return cls(
            # Chat
            chat_model_api_key=os.getenv("CHAT_MODEL_API_KEY"),
            chat_model_endpoint=os.getenv(
                "CHAT_MODEL_ENDPOINT",
                "https://career.azure-api.net/career-graph-ai/openai/v1/responses",
            ),
            chat_model=os.getenv("CHAT_MODEL", "gpt-4o-mini"),
            # Embeddings
            embed_model_api_key=os.getenv("EMBED_MODEL_API_KEY"),
            embed_model_endpoint=os.getenv(
                "EMBED_MODEL_ENDPOINT",
                "https://career.azure-api.net/career-graph-ai",
            ),
            embed_model=os.getenv("EMBED_MODEL", "text-embedding-3-large"),
            # Reranker
            cohere_rerank_api_key=os.getenv("RERANK_API_KEY") or os.getenv("COHERE_RERANK_API_KEY"),
            cohere_rerank_endpoint=os.getenv("RERANK_ENDPOINT") or os.getenv(
                "COHERE_RERANK_ENDPOINT",
                "https://career.azure-api.net/career-graph-ai/providers/cohere/v2/rerank",
            ),
            cohere_rerank_model=(
                os.getenv("RERANK_MODEL") or os.getenv("COHERE_RERANK_MODEL", "Cohere-rerank-v4.0-pro")
            ),
            # Cloud persistence
            kg_uri=os.getenv("NEO4J_URI") or os.getenv("KG_URI"),
            kg_user=os.getenv("NEO4J_USERNAME") or os.getenv("KG_USER"),
            kg_pass=os.getenv("NEO4J_PASSWORD") or os.getenv("KG_PASS"),
            kg_id=os.getenv("KG_ID") or os.getenv("AURA_INSTANCEID"),
            neo4j_database=os.getenv("NEO4J_DATABASE") or None,
            vector_endpoint=os.getenv("VECTOR_ENDPOINT"),
            vector_pass=os.getenv("VECTOR_PASS"),
            qdrant_collection=(
                os.getenv("collection_name") or os.getenv("QDRANT_COLLECTION", "career_roles")
            ),
            neo4j_batch_size=int(os.getenv("NEO4J_BATCH_SIZE", "1000")),
            qdrant_batch_size=int(os.getenv("QDRANT_BATCH_SIZE", "100")),
            # Paths
            onet_dir=_path("ONET_DIR", "Data/ONET"),
            esco_dir=_path(
                "ESCO_DIR",
                "Data/ESCO dataset - v1.2.1 - classification - en - csv",
            ),
            karrierewege_dir=_path("KARRIEREWEGE_DIR", "Data/Karrierewege"),
            graph_path=_path("GRAPH_PATH", "graph/graph.gpickle"),
            chroma_dir=_path("CHROMA_DIR", "index/chroma"),
            karrierewege_report_path=_path(
                "KARRIEREWEGE_REPORT_PATH",
                "artifacts/karrierewege/data_quality.json",
            ),
            # Tuning
            embed_batch_size=int(os.getenv("EMBED_BATCH_SIZE", "100")),
            similarity_threshold=float(os.getenv("SIMILARITY_THRESHOLD", "0.85")),
            retrieval_top_k=int(os.getenv("RETRIEVAL_TOP_K", "50")),
            rerank_top_n=int(os.getenv("RERANK_TOP_N", "8")),
            onet_importance_threshold=float(
                os.getenv("ONET_IMPORTANCE_THRESHOLD", "3.5")
            ),
            transition_min_count=int(os.getenv("TRANSITION_MIN_COUNT", "5")),
            transition_chunk_size=int(os.getenv("TRANSITION_CHUNK_SIZE", "200000")),
            transition_candidate_limit=int(os.getenv("TRANSITION_CANDIDATE_LIMIT", "12")),
            transition_traversal_limit=int(os.getenv("TRANSITION_TRAVERSAL_LIMIT", "8")),
            transition_smoothing_enabled=_bool("TRANSITION_SMOOTHING_ENABLED", True),
            transition_smoothing_neighbours=int(
                os.getenv("TRANSITION_SMOOTHING_NEIGHBOURS", "25")
            ),
            transition_smoothing_direct_weight=float(
                os.getenv("TRANSITION_SMOOTHING_DIRECT_WEIGHT", "0.91")
            ),
            transition_smoothing_temperature=float(
                os.getenv("TRANSITION_SMOOTHING_TEMPERATURE", "0.06")
            ),
            transition_smoothing_prior_strength=(
                float(os.environ["TRANSITION_SMOOTHING_PRIOR_STRENGTH"])
                if os.getenv("TRANSITION_SMOOTHING_PRIOR_STRENGTH")
                else None
            ),
            karrierewege_max_invalid_row_ratio=float(
                os.getenv("KARRIEREWEGE_MAX_INVALID_ROW_RATIO", "0.001")
            ),
            # Effort
            effort_weight_skill_gap=float(os.getenv("EFFORT_WEIGHT_SKILL_GAP", "0.35")),
            effort_weight_domain=float(os.getenv("EFFORT_WEIGHT_DOMAIN", "0.15")),
            effort_weight_empirical=float(os.getenv("EFFORT_WEIGHT_EMPIRICAL", "0.25")),
            effort_weight_transferability=float(os.getenv("EFFORT_WEIGHT_TRANSFERABILITY", "0.25")),
            effort_calibration_path=_path(
                "EFFORT_CALIBRATION_PATH",
                "artifacts/transition_effort/tes_calibration.json",
            ),
            # Link prediction
            link_prediction_enabled=_bool("LINK_PREDICTION_ENABLED", True),
            link_prediction_model_path=_path("LINK_PREDICTION_MODEL_PATH", "artifacts/link_prediction/link_predictor.json"),
            # Sequential ranking is opt-in: an artifact must have passed its
            # held-out promotion gate before serverless inference may load it.
            sequential_ranking_enabled=_bool("SEQUENTIAL_RANKING_ENABLED", False),
            sequential_ranking_artifact_path=_path(
                "SEQUENTIAL_RANKING_ARTIFACT_PATH",
                "artifacts/sequential_ranking/sequential_ranker.npz",
            ),
            # Agent orchestration
            use_langgraph=_bool("USE_LANGGRAPH", True),
        )
