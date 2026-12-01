# Career Intelligence Platform

FastAPI career recommendation service using a Neo4j knowledge graph, Qdrant role vectors, and a React frontend.

## Render deployment

Create a Python web service or Blueprint from this repository. `render.yaml` configures Python 3.13, dependency installation, the Uvicorn start command, and the `/health` check. Configure the chat, embedding, reranking, Neo4j, and Qdrant environment variables in Render; see `.env.example` for variable names. Do not commit credentials.

The checked-in `public_react/` bundle is served by the app. `/health` checks process availability, while `/api/status` reports graph and vector-store readiness. Populate the external stores separately, then verify the graph viewer and a real recommendation. Graph resources are cached in memory per process, so select an instance with sufficient RAM.

## Local start

Install `requirements.txt`, configure the environment, and run `uvicorn app:app --host 127.0.0.1 --port 8001`.

The reranker uses RERANK_API_KEY and RERANK_ENDPOINT, with RERANK_MODEL or COHERE_RERANK_MODEL. See .env.example for NVIDIA model and endpoint examples.
