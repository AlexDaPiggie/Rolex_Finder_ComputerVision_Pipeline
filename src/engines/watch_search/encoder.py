"""Encoders for the multi-brand gallery. Each index records its encoder."""
from src.config import get_settings

from src.engines.common.siglip_onnx import ImageEncoder

SIGLIP = "siglip2-base-patch16-256"
CLIP = "clip-vit-base-patch16"


class ClipEncoder:
    """CPU baseline using the same OpenAI CLIP checkpoint already used by Rolex Finder."""

    def __init__(self, threads):
        import torch
        from transformers import CLIPImageProcessor, CLIPVisionModelWithProjection

        torch.set_num_threads(threads)
        checkpoint = "openai/clip-vit-base-patch16"
        self.processor = CLIPImageProcessor.from_pretrained(checkpoint, local_files_only=True)
        self.model = CLIPVisionModelWithProjection.from_pretrained(checkpoint, local_files_only=True).eval()
        self.torch = torch

    def embed(self, images):
        with self.torch.inference_mode():
            batch = self.processor(images=images, return_tensors="pt")
            return self.model(**batch).image_embeds.numpy()


def make_encoder(encoder_id):
    settings = get_settings()
    threads = settings.ort_threads
    if encoder_id == SIGLIP:
        return ImageEncoder(str(settings.siglip_onnx), threads)
    if encoder_id == CLIP:
        return ClipEncoder(threads)
    raise ValueError(f"Unknown watch search encoder: {encoder_id}")
