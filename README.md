# Career Intelligence Platform

FastAPI career recommendation service using a Neo4j knowledge graph, Qdrant role vectors, and a React frontend.

## Vercel deployment

Import this repository as a FastAPI project on Vercel. `app.py` exports the FastAPI application, and `vercel.json` sets the function duration and includes the graph viewer, frontend bundle, and link prediction model. Enable Fluid compute so the function can run for up to 300 seconds. Configure the chat, embedding, reranking, Neo4j, and Qdrant environment variables in Vercel; see `.env.example` for names and endpoint examples. Do not commit credentials.

The first request to a new function instance loads the graph and recommendation resources and may take over a minute. The frontend displays a loading indicator. Each serverless instance initializes independently, and subsequent requests may encounter another cold start. Verify `/health`, `/api/status`, the graph viewer, and a real chat after deployment. `/health` reports only process availability.

The reranker uses RERANK_API_KEY and RERANK_ENDPOINT, with RERANK_MODEL or COHERE_RERANK_MODEL.

## Local start

Install `requirements.txt`, configure the environment, and run `uvicorn app:app --host 127.0.0.1 --port 8001`.
