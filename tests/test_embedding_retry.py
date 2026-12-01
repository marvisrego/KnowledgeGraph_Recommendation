import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.embeddings_index import embed_texts


class EmbeddingRetryTests(unittest.TestCase):
    def setUp(self):
        self.settings = SimpleNamespace(
            embed_model_api_key="not-a-real-key",
            embed_model_endpoint="https://example.invalid",
            embed_model="test-model",
            embed_batch_size=100,
        )

    @patch("src.embeddings_index.time.sleep")
    @patch("src.embeddings_index._post_json")
    def test_retries_transient_timeout(self, post_json, sleep):
        post_json.side_effect = [
            RuntimeError("[embeddings_index] HTTP 408"),
            {"data": [{"index": 0, "embedding": [1.0, 0.0]}]},
        ]

        result = embed_texts(["role"], self.settings)

        self.assertEqual(result, [[1.0, 0.0]])
        self.assertEqual(post_json.call_count, 2)
        sleep.assert_called_once_with(1)

    @patch("src.embeddings_index.time.sleep")
    @patch("src.embeddings_index._post_json")
    def test_does_not_retry_invalid_request(self, post_json, sleep):
        post_json.side_effect = RuntimeError("[embeddings_index] HTTP 400")

        with self.assertRaisesRegex(RuntimeError, "HTTP 400"):
            embed_texts(["role"], self.settings)

        self.assertEqual(post_json.call_count, 1)
        sleep.assert_not_called()

    @patch("src.embeddings_index._wait_for_nvidia_slot")
    @patch("src.embeddings_index._post_json")
    def test_nvidia_embeddings_use_the_expected_request_format(self, post_json, wait):
        self.settings.embed_model = "Nemotron-3.5-Embed-8B-BF16"
        self.settings.embed_model_endpoint = "https://integrate.api.nvidia.com/v1/embeddings"
        post_json.side_effect = lambda url, payload, headers: {
            "data": [
                {"index": i, "embedding": [float(text)]}
                for i, text in reversed(list(enumerate(payload["input"])))
            ]
        }

        result = embed_texts([str(i) for i in range(33)], self.settings, input_type="query")

        self.assertEqual(result, [[float(i)] for i in range(33)])
        self.assertEqual(wait.call_count, 2)
        self.assertEqual([len(call.args[1]["input"]) for call in post_json.call_args_list], [32, 1])
        url, payload, headers = post_json.call_args.args
        self.assertEqual(url, self.settings.embed_model_endpoint)
        self.assertEqual(payload["model"], "nvidia/nemotron-3.5-embed-8b")
        self.assertEqual(payload["input_type"], "query")
        self.assertEqual(headers["Authorization"], "Bearer not-a-real-key")


if __name__ == "__main__":
    unittest.main()
