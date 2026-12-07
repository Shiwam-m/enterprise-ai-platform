from dataclasses import dataclass
from pathlib import Path 
import fitz 



@dataclass(frozen=True)
class PDFPage:
    """
    Represent text extraction from one PDF Page 
    """
    page_number: int 
    content: str 


class PDFRetriever:
    """
    Responsibility for reading PDF PDF files and extracting page-level text. 

    It does not: 
    - create embeddings 
    - perform vector search 
    - call an LLM 
    - generate prompts
    """

    def load_pdf(self, pdf_path: Path | str) -> list[PDFPage]:
        """
        Extract text from every page of the PDF.
        Args: 
            pdf_path: Path fo the PDF document.
        Return: 
            A list of the PDFPage object.
        """
        
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(
                f"PDF not found {pdf_path}"
            )

        if pdf_path.suffix.lower() != ".pdf":
            raise ValueError(
                f"Extracted a PDF file, got: {pdf_path.suffix}"
            )

        document = fitz.open(pdf_path)
        pages = []

        try: 
            for page_index, page in enumerate(document):
                text = page.get_text("text").strip()

                if not text: 
                    continue

                pages.append(PDFPage(page_number=page_index + 1, content=text))
                
        finally:
            document.close()
        return pages 

pdf_retriever = PDFRetriever()
