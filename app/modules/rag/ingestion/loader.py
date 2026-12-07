import os 
import logging
from langchain_community.document_loaders import PyPDFLoader
from langsmith import traceable


logger = logging.getLogger(__name__)

@traceable(run_type="tool")
def load_pdf(file_path: str):
    """
    Load and extract text from a PDF file.

    Args:
    file_path (str): Path to the PDF file.

    Validation steps:
        - 1. Input must be a non-empty string
        - 2. File must exist in the system
        - 3. File must be a .pdf file
        -    Load PDF
        - 4. PDF must contain readable content

    Returns:
        list: Extracted documents from PDF.

    Raises:
        ValueError: If input is invalid or file is not a PDF
        FileNotFoundError: If file does not exist
    """

    try:
      
        if not file_path or not isinstance(file_path, str):
            raise ValueError("Invalid file path provider")
    
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not file_path.lower().endswith(".pdf"):
            raise ValueError("Only PDF files are supported")
        
        loader = PyPDFLoader(file_path)
        documents = loader.load()

        if not documents:
            raise ValueError("No content extracted from PDF")
        return documents
    
    except Exception as e:
        logger.error(f"error loading PDF {file_path}: {str(e)}")
        raise 

