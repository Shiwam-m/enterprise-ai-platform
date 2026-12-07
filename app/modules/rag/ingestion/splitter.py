from langchain_text_splitters import RecursiveCharacterTextSplitter

from langsmith import traceable

@traceable
def get_text_splitter(chunk_size: int = 700, chunk_overlap: int = 150): 
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative")

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")
    
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, 
        chunk_overlap=chunk_overlap
    )
