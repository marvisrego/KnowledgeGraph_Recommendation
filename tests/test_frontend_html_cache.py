"""Check SPA caching and API behavior through the ASGI application."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
import networkx as nx
import career_kg_web


class FrontendTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.dist = self.root / "public_react"
        self.dist.mkdir()
        (self.dist / "index.html").write_text("<html>first</html>", encoding="utf-8")
        with patch.object(career_kg_web, "__file__", str(self.root / "career_kg_web.py")), patch.object(career_kg_web.Settings, "from_env"):
            self.client = TestClient(career_kg_web.create_app())
        self.addCleanup(self.client.close)

    def test_html_is_never_conditionally_cached(self):
        for path in ("/", "/index.html", "/career-paths"):
            response = self.client.get(path, headers={"If-None-Match": '"old"'})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["cache-control"], "no-store")
            self.assertNotIn("etag", response.headers)
            self.assertIn("first", response.text)
            self.assertEqual(self.client.head(path).status_code, 200)

    def test_static_assets_keep_conditional_cache(self):
        (self.dist / "assets").mkdir()
        (self.dist / "assets" / "app.js").write_text("hello", encoding="utf-8")
        response = self.client.get("/assets/app.js")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/assets/app.js", headers={"If-None-Match": response.headers["etag"]}).status_code, 304)
        self.assertEqual(self.client.get("/assets/missing.js").status_code, 404)
        self.assertEqual(self.client.get("/api/missing").status_code, 404)

    def test_health_and_chat_validation(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        self.assertEqual(self.client.post("/api/chat", json={}).status_code, 400)
        self.assertEqual(self.client.post("/api/chat", json={"messages": [{"role": "assistant"}]}).status_code, 400)

    def test_missing_frontend(self):
        (self.dist / "index.html").unlink()
        self.assertEqual(self.client.get("/").status_code, 503)

    def test_graph_status_and_chat_use_existing_pipeline(self):
        graph = nx.MultiDiGraph()
        graph.add_node("role", type="role", source="onet", title="Role")
        with patch.object(career_kg_web, "load_graph_from_neo4j", return_value=graph), \
             patch.object(career_kg_web, "load_qdrant_collection", return_value=object()), \
             patch.object(career_kg_web, "run_query", return_value={"message": "Working"}):
            with patch.object(career_kg_web, "__file__", str(self.root / "career_kg_web.py")), \
                 patch.object(career_kg_web.Settings, "from_env") as settings:
                settings.return_value.use_langgraph = False
                settings.return_value.transition_smoothing_enabled = False
                settings.return_value.link_prediction_enabled = False
                settings.return_value.sequential_ranking_enabled = False
                settings.return_value.chat_model = "chat"
                settings.return_value.embed_model = "embed"
                settings.return_value.cohere_rerank_model = "rerank"
                with TestClient(career_kg_web.create_app()) as client:
                    self.assertTrue(client.get("/api/status").json()["ready"])
                    self.assertEqual(client.get("/api/graph-data").json()["stats"]["total_nodes"], 1)
                    response = client.post("/api/chat", json={"messages": [{"role": "user", "content": "Hello"}]})
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json()["message"], "Working")
