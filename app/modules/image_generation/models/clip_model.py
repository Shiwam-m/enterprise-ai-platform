import threading
import torch
from transformers import (CLIPModel, CLIPProcessor,)


class CLIPService:
    """
    Enterprise CLIP Service

    - Lazy Loading
    - Singleton Instance
    - Thread Safe
    - Image Embedding
    - Text Embedding
    """

    def __init__(self):

        # self.device = DEVICE
        self.device = ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.processor = None
        self._lock = threading.Lock()  # Threading learn why and how it work

    def _load_model(self):

        """
        Load CLIP model only once.
        """

        if self.model is not None:
            return

        with self._lock:
            if self.model is not None:
                return
            self.model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(self.device)
            self.processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
            self.model.eval()


    def encode_image(self, image):
        self._load_model()
        inputs = self.processor(images=image, return_tensors="pt")

        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            output = self.model.get_image_features(**inputs)
            # Transformers compatibility
            if isinstance(output, torch.Tensor):
                features = output

            elif hasattr(output, "image_embeds"):
                features = output.image_embeds

            elif hasattr(output, "pooler_output"):
                features = output.pooler_output

            elif hasattr(output, "last_hidden_state"):
                features = output.last_hidden_state.mean(dim=1)

            else:
                raise RuntimeError(
                    f"Unsupported output type: {type(output)}"
                )

            features = features / features.norm(dim=-1, keepdim=True)
        return features.cpu().numpy()[0]



    def encode_text(self, text):

        self._load_model()

        inputs = self.processor(
            text=[text],
            return_tensors="pt",
            padding=True,
            truncation=True,
        )

        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():

            output = self.model.get_text_features(**inputs)

            if isinstance(output, torch.Tensor):
                features = output

            elif hasattr(output, "text_embeds"):
                features = output.text_embeds

            elif hasattr(output, "pooler_output"):
                features = output.pooler_output

            elif hasattr(output, "last_hidden_state"):
                features = output.last_hidden_state.mean(dim=1)

            else:
                raise RuntimeError(f"Unsupported output type: {type(output)}")

            features = features / features.norm(dim=-1, keepdim=True)
        return features.cpu().numpy()[0]

clip_service = CLIPService()
