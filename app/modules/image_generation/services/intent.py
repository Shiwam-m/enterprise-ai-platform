from enum import Enum

class Intent(str, Enum):
    CHAT = "chat"
    IMAGE_SEARCH = "image_search"
    IMAGE_GENERATION = "image_generation"

generation_words = [
    "generate",
    "create",
    "design",
    "make",
    "draw"
]

search_words = [
    "search",
    "find",
    "show",
    "similar"
]

def detect_intent(query:str, has_image=False):
    if has_image:
        return Intent.IMAGE_GENERATION

    query = query.lower()

    if any(word in query for word in generation_words):
        return Intent.IMAGE_GENERATION

    if any(word in query for word in search_words):
        return Intent.IMAGE_SEARCH
    
    return Intent.CHAT