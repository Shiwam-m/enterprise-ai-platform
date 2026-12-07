"""Shared lightweight module stubs for fast isolated unit & API tests."""

import sys
import types

_STUBS_INSTALLED = False
SD_LOAD_CALLS: list[tuple] = []


def install_test_stubs() -> None:
    """Install in-memory stubs for heavy/external ML, DB, and crawler libraries."""
    global _STUBS_INSTALLED
    if _STUBS_INSTALLED:
        return

    for name in (
        "crawl4ai",
        "crawl4ai.content_filter_strategy",
        "crawl4ai.markdown_generation_strategy",
        "feedparser",
        "langchain_ollama",
        "langchain_postgres",
        "langchain_community",
        "langchain_community.document_loaders",
        "langchain_text_splitters",
        "torch",
        "transformers",
        "diffusers",
    ):
        if name not in sys.modules:
            sys.modules[name] = types.ModuleType(name)

    sys.modules["crawl4ai"].AsyncWebCrawler = object
    sys.modules["crawl4ai"].CacheMode = type("CacheMode", (), {"BYPASS": "bypass"})
    sys.modules["crawl4ai"].CrawlerRunConfig = lambda **kw: None
    sys.modules["crawl4ai.content_filter_strategy"].PruningContentFilter = lambda **kw: None
    sys.modules["crawl4ai.markdown_generation_strategy"].DefaultMarkdownGenerator = lambda **kw: None

    sys.modules["feedparser"].parse = lambda url: type("Feed", (), {"entries": []})()

    class DummyLLM:
        def __init__(self, model=None, temperature=0.0):
            self.model = model
            self.temperature = temperature

        def with_structured_output(self, *args, **kwargs):
            return self

        def invoke(self, *args, **kwargs):
            return type("Resp", (), {"content": ""})()

        def __call__(self, *args, **kwargs):
            return self.invoke(*args, **kwargs)

    class DummyEmbeddings:
        def __init__(self, model=None):
            self.model = model

        def embed_documents(self, texts):
            return [[0.0] * 4 for _ in texts]

        def embed_query(self, text):
            return [0.0] * 4

    class DummyPGVector:
        def __init__(self, embeddings=None, collection_name=None, connection=None, use_jsonb=True):
            self.embeddings = embeddings
            self.collection_name = collection_name
            self.connection = connection
            self.use_jsonb = use_jsonb

        def similarity_search(self, query="", k=3, filter=None):
            return []

        def similarity_search_with_score(self, query="", k=3, filter=None):
            return []

        def add_documents(self, docs, ids=None):
            return ids or []

        def delete(self, ids=None):
            return True

    class DummySplitter:
        def __init__(self, chunk_size=700, chunk_overlap=150):
            self.chunk_size = chunk_size
            self.chunk_overlap = chunk_overlap

        def split_documents(self, docs):
            return list(docs)

    sys.modules["langchain_ollama"].ChatOllama = DummyLLM
    sys.modules["langchain_ollama"].OllamaEmbeddings = DummyEmbeddings
    sys.modules["langchain_postgres"].PGVector = DummyPGVector
    sys.modules["langchain_community.document_loaders"].PyPDFLoader = object
    sys.modules["langchain_text_splitters"].RecursiveCharacterTextSplitter = DummySplitter

    sys.modules["torch"].cuda = type("cuda", (), {"is_available": staticmethod(lambda: False)})
    sys.modules["torch"].float16 = "float16"
    sys.modules["torch"].no_grad = lambda: None
    sys.modules["transformers"].CLIPModel = object
    sys.modules["transformers"].CLIPProcessor = object

    def _fake_from_single_file(*args, **kwargs):
        SD_LOAD_CALLS.append(args)
        return type("Pipe", (), {"to": lambda self, dev: self})()

    sys.modules["diffusers"].StableDiffusionPipeline = type(
        "SDP", (), {"from_single_file": staticmethod(_fake_from_single_file)}
    )
    sys.modules["diffusers"].StableDiffusionImg2ImgPipeline = type(
        "SDIP", (), {"from_single_file": staticmethod(_fake_from_single_file)}
    )

    _STUBS_INSTALLED = True
