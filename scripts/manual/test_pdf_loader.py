from app.core.config import settings
from app.modules.prompt_generation.services.pdf_retriever import pdf_retriever

pdf_path = settings.KNOWLEDGE_BASE_DIR / "icici" / "ICICI_Group_Brand_Guidelines_Manual.pdf"
text = pdf_retriever.load_pdf(pdf_path)

print("=" * 80)
print(text[:300])
print("=" * 80)