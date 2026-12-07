import unittest
from unittest.mock import MagicMock, patch
from langchain_core.documents import Document

from tests._stubs import install_test_stubs

install_test_stubs()

from app.core.exceptions import ValidationError  # noqa: E402
from app.modules.rag.router.ai_router import RouteResponse  # noqa: E402
from app.modules.rag.router.router_prompt import ROUTER_SYSTEM_PROMPT  # noqa: E402
import app.modules.rag.service as rag_service  # noqa: E402
import app.modules.rag.ingestion.markdown_ingestion as md_ing  # noqa: E402
import app.modules.rag.ingestion.pdf_ingestion as pdf_ing  # noqa: E402


class TestRagModule(unittest.TestCase):
    def test_router_prompt_consistency(self) -> None:
        self.assertNotIn("single_chat", ROUTER_SYSTEM_PROMPT)
        self.assertNotIn("Multi_bank", ROUTER_SYSTEM_PROMPT)
        self.assertIn("general_chat", ROUTER_SYSTEM_PROMPT)
        self.assertIn("single_bank", ROUTER_SYSTEM_PROMPT)
        self.assertIn("multi_bank", ROUTER_SYSTEM_PROMPT)

    def test_ask_question_general_chat_branch(self) -> None:
        route = RouteResponse(route="general_chat", banks=[])
        with (
            patch.object(rag_service, "detect_route", return_value=route),
            patch.object(rag_service, "general_chat", return_value={"route": "General Chat", "response": "Hi"}) as mock_gc,
        ):
            res = rag_service.ask_question("Who is the CEO?")
            mock_gc.assert_called_once_with("Who is the CEO?")
            self.assertEqual(res["response"], "Hi")

    def test_ask_question_single_bank_with_docs_and_empty_docs(self) -> None:
        route = RouteResponse(route="single_bank", banks=["icici"])
        doc = Document(page_content="ICICI home loan starts at 8.75%", metadata={"chunk_id": "c-1"})
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = type("Msg", (), {"content": "Starts at 8.75%."})()

        with (
            patch.object(rag_service, "detect_route", return_value=route),
            patch.object(rag_service, "retrieve_documents", return_value=[doc]),
            patch.object(rag_service, "chain", mock_chain),
        ):
            res = rag_service.ask_question("ICICI home loan rate?")
            self.assertEqual(res["route"], "single_bank")
            self.assertEqual(res["tenant_ids"], ["icici"])
            self.assertEqual(res["documents_retrieved"], 1)
            self.assertEqual(res["response"], "Starts at 8.75%.")
            self.assertEqual(res["retrieved_chunks"][0]["chunk_id"], "c-1")

        empty_banks_route = RouteResponse(route="single_bank", banks=[])
        with (
            patch.object(rag_service, "detect_route", return_value=empty_banks_route),
            patch.object(rag_service, "retrieve_documents") as mock_ret,
        ):
            res_no_banks = rag_service.ask_question("Some bank?")
            mock_ret.assert_not_called()
            self.assertEqual(res_no_banks["tenant_ids"], [])
            self.assertEqual(res_no_banks["documents_retrieved"], 0)

        with (
            patch.object(rag_service, "detect_route", return_value=route),
            patch.object(rag_service, "retrieve_documents", return_value=[]),
        ):
            res_empty = rag_service.ask_question("Unknown product?")
            self.assertEqual(res_empty["documents_retrieved"], 0)
            self.assertEqual(res_empty["response"], "No relevant documents found.")

    def test_pdf_ingestion_populates_full_metadata(self) -> None:
        fake_vs = MagicMock()
        fake_docs = [Document(page_content="Page text", metadata={})]
        with (
            patch.object(pdf_ing, "load_pdf", return_value=fake_docs),
            patch.object(pdf_ing, "get_vector_store", return_value=fake_vs),
        ):
            count = pdf_ing.ingest_pdf(
                file_path="sample.pdf",
                tenant_ids=["icici"],
                knowledge_base="brand",
                company_name="icici",
                document_type="manual",
                location="India",
            )
            self.assertEqual(count, 1)
            added_docs = fake_vs.add_documents.call_args.args[0]
            meta = added_docs[0].metadata
            self.assertEqual(meta["tenant_id"], "icici")
            self.assertEqual(meta["knowledge_base"], "brand")
            self.assertEqual(meta["company_name"], "icici")
            self.assertEqual(meta["document_type"], "manual")
            self.assertEqual(meta["location"], "India")

    def test_ingestion_rejects_empty_tenant_ids(self) -> None:
        with self.assertRaises(ValidationError):
            pdf_ing.ingest_pdf("sample.pdf", [], "kb", "co", "manual")
        with self.assertRaises(ValidationError):
            md_ing.ingest_markdown("sample.md", [], "kb", "co", "website")


if __name__ == "__main__":
    unittest.main()
