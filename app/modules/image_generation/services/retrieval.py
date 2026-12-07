from app.observability.tracing import traceable
from app.modules.image_generation.models.clip_model import clip_service
from app.modules.image_generation.services.vector_index import image_index


@traceable(run_type="retriever", name="image_search_text")
def search_text(query, top_k=5):
    query_embedding = clip_service.encode_text(query)
    return image_index.search(query_embedding.astype("float32"), top_k)


@traceable(run_type="retriever", name="image_search_similar")
def search_image(image, top_k=5):
    image_embedding = clip_service.encode_image(image)
    return image_index.search(image_embedding.astype("float32"), top_k)
