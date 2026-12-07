import inspect
import unittest
from unittest.mock import patch

from tests._stubs import install_test_stubs

install_test_stubs()

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
import app.modules.rag.api as rag_api  # noqa: E402
import app.observability.metrics as obs_metrics  # noqa: E402


class TestApiRoutesAndObservability(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app, raise_server_exceptions=False)

    def test_root_and_health_endpoints(self) -> None:
        r_root = self.client.get("/")
        self.assertEqual(r_root.status_code, 200)
        self.assertEqual(r_root.json()["service"], "Enterprise AI Platform")

        r_health = self.client.get("/health")
        self.assertEqual(r_health.status_code, 200)
        self.assertEqual(r_health.json()["status"], "healthy")
        self.assertIn("X-Request-ID", r_health.headers)
        self.assertIn("X-Process-Time-Ms", r_health.headers)

    def test_api_v1_prefix_and_custom_request_id(self) -> None:
        r_v1 = self.client.get("/api/v1/rag/home", headers={"X-Request-ID": "unit-req-123"})
        self.assertEqual(r_v1.status_code, 200)
        self.assertEqual(r_v1.json(), {"message": "Enterprise Multi RAG running"})
        self.assertEqual(r_v1.headers["X-Request-ID"], "unit-req-123")

        r_unprefixed = self.client.get("/rag/home")
        self.assertEqual(r_unprefixed.status_code, 404)

    def test_openapi_contains_expected_paths(self) -> None:
        spec = self.client.get("/openapi.json").json()
        expected = {
            "/",
            "/health",
            "/health/ready",
            "/metrics",
            "/api/v1/rag/home",
            "/api/v1/rag/ask",
            "/api/v1/rag/update-chunk",
            "/api/v1/crawler/banks",
            "/api/v1/crawler/news",
            "/api/v1/crawler/all",
            "/api/v1/image/assistant",
            "/api/v1/prompt",
        }
        self.assertTrue(expected.issubset(set(spec["paths"].keys())))

    def test_readiness_and_metrics(self) -> None:
        with patch.object(obs_metrics, "_check_postgres", return_value={"status": "up"}):
            r_ok = self.client.get("/health/ready")
            self.assertEqual(r_ok.status_code, 200)
            self.assertEqual(r_ok.json()["status"], "ready")

        with patch.object(obs_metrics, "_check_postgres", return_value={"status": "down", "detail": "offline"}):
            r_down = self.client.get("/health/ready")
            self.assertEqual(r_down.status_code, 503)
            self.assertEqual(r_down.json()["status"], "degraded")

        r_metrics = self.client.get("/metrics")
        self.assertEqual(r_metrics.status_code, 200)
        self.assertGreaterEqual(r_metrics.json()["total_requests"], 2)

    def test_global_exception_handlers_do_not_leak_tracebacks(self) -> None:
        with patch.object(rag_api, "ask_question", side_effect=RuntimeError("db_secret_leak")):
            r_500 = self.client.post("/api/v1/rag/ask", json={"question": "hello"})
            self.assertEqual(r_500.status_code, 500)
            self.assertEqual(
                r_500.json(),
                {"error": "internal_server_error", "detail": "An internal error occurred."},
            )

        with patch.object(rag_api, "update_specific_chunk", side_effect=ValueError("Chunk ID 'x' missing")):
            r_404 = self.client.post(
                "/api/v1/rag/update-chunk",
                json={"chunk_id": "x", "new_text": "updated"},
            )
            self.assertEqual(r_404.status_code, 404)
            self.assertEqual(r_404.json()["error"], "not_found")

    def test_blocking_endpoints_are_sync_and_reject_blank_question(self) -> None:
        import app.modules.image_generation.api as img_api

        self.assertFalse(inspect.iscoroutinefunction(rag_api.ask))
        self.assertFalse(inspect.iscoroutinefunction(rag_api.update_chunk))
        self.assertFalse(inspect.iscoroutinefunction(img_api.assistant))

        r_blank = self.client.post("/api/v1/rag/ask", json={"question": "   "})
        self.assertEqual(r_blank.status_code, 422)


if __name__ == "__main__":
    unittest.main()
