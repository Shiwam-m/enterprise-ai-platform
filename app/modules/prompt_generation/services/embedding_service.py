from typing import Sequence
from app.infrastructure.llm.ollama_client import get_embeddings
from app.modules.prompt_generation.services.chunker import DocumentChunk


class EmbeddingService:
    """
    Create vector embedding for document chunks. 
    Responsibility: 
        - DocumentChunk -> embeddings vector 
    This class does not:
        - load PDFs
        - split documents 
        - perform retrival 
        - call the prompt-generation LLM 
    """ 

    def __init__(self, model_name: str | None = None) -> None:
        self._embedding = get_embeddings(model=model_name)


    def embed_chunks(self, chunks:Sequence[DocumentChunk]) -> list[list[float]]:
        """
        Convert document chunks into embedding vectors.
        Args: 
            - chunks: Document chunks produced by DocumentChunker.
        Returns: 
            - One embedding vector for each chunk.
        """
        if not chunks: 
            return []

        text = [chunk.content for chunk in chunks]
        return self._embedding.embed_documents(text)


    def embed_query(self, query:str) -> list[float]:

        if not query.strip():
            raise ValueError("Query cannot be empty.")
        
        return self._embedding.embed_query(query)


embedding_service = EmbeddingService()