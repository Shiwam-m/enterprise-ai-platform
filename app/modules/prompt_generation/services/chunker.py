from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentChunk:
    """
    Represent the single chunk of extracted document text
    """
    content: str 
    page_number: int 

class DocumentChunker:
    """
    split document text into smaller chunks. 

    This class is intentionally independent of: 
    - PDF loading 
    - embeddings
    - vector database
    - LLMs
    """ 

    # Why return None 
    def __init__(self, chunk_size:int=1200, chunk_overlap:int=20) -> None:
        if chunk_size <= 0:
            raise ValueError("Chunk size must be greater then zero")

        if chunk_overlap < 0:
            raise ValueError("chunk_overlap cannot be negative")

        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller then chunk_size")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap


    def split(self, text:str, page_number:int) -> list[DocumentChunk]:
        if not text.strip():
            return []

        chunks: list[DocumentChunk] = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = min(start + self.chunk_size, text_length)

            chunk_text = text[start:end].strip()

            if chunk_text:
                chunks.append(DocumentChunk(content=chunk_text, page_number=page_number))

            if end >= text_length:
                break 
            start = end - self.chunk_overlap

        return chunks

        
document_chunker = DocumentChunker() 
