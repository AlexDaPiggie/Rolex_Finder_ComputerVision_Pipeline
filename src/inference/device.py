import torch

from src.config import get_settings

def resolve_device():
    requested = get_settings().model_device
    if requested == "auto": 
        requested = "cuda" if torch.cuda.is_available() else "cpu"

    if requested == "cuda" and not torch.cuda.is_available():
        raise RuntimeError(
            "CUDA was not requested through MODEL_DEVICE, but toch.cuda.is_avaliable() is false"
        )
    
    return torch.device (requested)