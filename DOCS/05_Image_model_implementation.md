# Image Model Implementation (`CLIP` + `Stable Diffusion` + `Prompt Engine`)

This guide explains how visual search, text-to-image generation, image-to-image generation, and brand-guided prompt creation work in `app/modules/image_generation/` and `app/modules/prompt_generation/`.

---

## 1. End-to-End Architecture

```mermaid
flowchart LR
    Req["POST /api/v1/image/assistant\n(query + optional image_file)"] --> Intent["detect_intent()\nservices/intent.py"]

    Intent -->|"has_image or generate/create/design/make/draw"| Gen["IMAGE_GENERATION"]
    Intent -->|"search/find/show/similar"| Search["IMAGE_SEARCH"]
    Intent -->|"other text"| Chat["CHAT -> rag.service.ask_question()"]

    Search --> CLIPText["CLIPService.encode_text()"]
    CLIPText --> VecIdx["ImageVectorIndex.search()\ndata/embeddings/icici_card.npy"]
    VecIdx --> SearchOut["Top-k matching card paths + scores"]

    Gen -->|"No image_file"| Txt2Img["DiffusionService.generate_text()"]
    Gen -->|"With image_file"| TempSave["Save to data/temp/<uuid>_<name>"]
    TempSave --> CLIPImg["CLIPService.encode_image()"]
    CLIPImg --> Top3["ImageVectorIndex.search(top_k=3)"]
    Top3 --> PromptBuild["Inject top-3 card filenames\nas reference style"]
    PromptBuild --> Img2Img["DiffusionService.generate_image(strength=0.5)"]

    Txt2Img --> SavePNG["save_image() -> data/generated/<uuid>.png"]
    Img2Img --> SavePNG
```

---

## 2. Intent Detection (`services/intent.py`)

`detect_intent(query, has_image=False)` uses deterministic priority rules:
1. If an `image_file` is uploaded (`has_image=True`) -> always `Intent.IMAGE_GENERATION`.
2. If `query.lower()` contains any of `["generate", "create", "design", "make", "draw"]` -> `Intent.IMAGE_GENERATION`.
3. If `query.lower()` contains any of `["search", "find", "show", "similar"]` -> `Intent.IMAGE_SEARCH`.
4. Otherwise -> `Intent.CHAT` (delegates to `app/modules/rag/service.py` -> `ask_question(query)`).

---

## 3. CLIP Visual Embeddings & Vector Index

### `CLIPService` (`models/clip_model.py`)
- **Model**: `openai/clip-vit-base-patch32` (`CLIPModel` + `CLIPProcessor`).
- **Lazy Thread-Safe Singleton**: `_load_model()` uses `threading.Lock()` so weights load once on first call (`encode_image` or `encode_text`).
- **Normalization**: Output feature vectors are L2-normalized (`features / features.norm(dim=-1, keepdim=True)`), so dot product equals cosine similarity.

### `ImageVectorIndex` (`services/vector_index.py`)
- **Source Dataset**: `data/image_reference/` (`Hdfc_card/` with 9 images, `icici_images/` with 29 images = `38` reference cards).
- **Index Files**:
  - `data/embeddings/icici_card.npy` (`float32` matrix of shape `(38, 512)`)
  - `data/embeddings/metadata.json` (list of `{"idx": i, "image_path": "Hdfc_card/..."}`)
- **Path Portability**: `create()` stores POSIX relative paths relative to `settings.REFERENCE_IMAGE_DIR`; `search()` resolves them back to full paths on the active OS via `_resolve_image_path()`.
- **Startup Behavior**: `load()` reads `.npy` + `.json` directly; if missing, `create()` builds and saves them automatically.

---

## 4. Stable Diffusion Pipelines (`models/diffusion_model.py`)

### `DiffusionService`
- **Model Checkpoint**: Single-file `.safetensors` checkpoint loaded from `settings.MODEL_PATH` using `torch.float16` on `cuda` (if available) or `cpu`.
- **Lazy Loading**: `_load_pipelines()` is guarded by `threading.Lock()` and runs only when `generate_text()` or `generate_image()` is invoked—so starting FastAPI does not load multi-GB weights or fail if `MODEL_PATH` is unset.
- **Pipelines**:
  - `text_pipe`: `StableDiffusionPipeline.from_single_file(...)`
  - `image_pipe`: `StableDiffusionImg2ImgPipeline.from_single_file(...)` (`strength=0.5`)

### Reference-Guided `img2img` (`services/image_generator.py`)
1. Saves uploaded `image_file` temporarily inside `data/temp/`.
2. Opens image in RGB and retrieves the top-3 visually similar reference cards via `search_image(input_image, top_k=3)`.
3. Builds an enriched prompt appending the top-3 filenames (`Reference style: ...`) plus `"premium banking card, realistic, high quality"`.
4. Runs `diffusion_service.generate_image(...)`, deletes the temp file, and writes the output PNG to `data/generated/<uuid>.png`.

---

## 5. Connecting `POST /api/v1/prompt` Before Generation

You can combine **Prompt Generation** and **Image Generation** in a two-step workflow:
1. Call `POST /api/v1/prompt` with a short idea (e.g., `"Design an ICICI Bank debit card web banner"`). It retrieves exact colour RGB codes and identifier rules from `ICICI_Group_Brand_Guidelines_Manual.pdf`.
2. Pass the returned `final_prompt` into `POST /api/v1/image/assistant` (`query="design " + final_prompt`) to generate the brand-grounded visual.
