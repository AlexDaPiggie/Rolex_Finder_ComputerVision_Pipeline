"""Lazy standard Rolex models and classification pipeline."""
import os
from pathlib import Path

from PIL import Image
import torch

from src.inference.rolex_classifier import build_eval_transform, create_model
from src.identify.clip_matcher import rank_variants, rank_variants_head
from src.identify.variants import load_catalog, variants_family
from src.identify.summary import format_model_name
from src.inference.device import resolve_device
from src.inference.timing import timed

PROJECT_ROOT = Path(__file__).resolve().parents[2]
VARIANT_CATALOG_PATH = PROJECT_ROOT / 'src/identify/rolex_variants.json'
MODEL_PATH = PROJECT_ROOT / 'models/rolex_classifier_model.pt'
HEAD_PATH = PROJECT_ROOT / 'models/clip_head.pt'
VARIANT_HEAD_PATH = PROJECT_ROOT / 'models/variant_head.pt'
OPEN_SET_PATH = PROJECT_ROOT / 'models/open_set.pt'

variant_catalog = load_catalog(VARIANT_CATALOG_PATH)
device = resolve_device()
model = None
class_names = []

def load_model(): 
    '''
    This function is simply to load DL model to reuse it in the future
    '''
    global model, class_names
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f'EfficientNet checkpoint not found: {MODEL_PATH}')
    checkpoint = torch.load (MODEL_PATH, map_location = device)
    class_names = checkpoint ['class_names']
    model = create_model (
        num_classes=len(class_names),
        pretrained=False,
    ).to(device)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()

_head = None

def get_head():
    '''
    Linear family head on CLIP image embeddings (trained by src/training/clip_head.py). It copes with real photos
    better than the EfficientNet. Set FAMILY_MODEL=effnet to use the EfficientNet instead.
    '''
    global _head
    if _head is None:
        _head = False
        if HEAD_PATH.exists() and os.getenv('FAMILY_MODEL', 'clip_head') != 'effnet':
            head = torch.load (HEAD_PATH, map_location = device, weights_only = True)
            _head = head
    return _head or None

_variant_head = None

def get_variant_head():
    '''Trained variant head (see src/training/variant_head.py). Set VARIANT_MODEL=zero_shot to use the text prompts only.'''
    global _variant_head
    if _variant_head is None:
        _variant_head = False
        if VARIANT_HEAD_PATH.exists() and os.getenv('VARIANT_MODEL', 'head') != 'zero_shot':
            _variant_head = torch.load (VARIANT_HEAD_PATH, map_location = 'cpu', weights_only = True)
    return _variant_head or None

_open_set = None

def get_open_set():
    '''
    Gate for photos of watches that are not a Rolex we know (src/training/open_set_gate.py). Off unless OPEN_SET=on.
    '''
    global _open_set
    if _open_set is None:
        if os.getenv('OPEN_SET', 'off') == 'on' and OPEN_SET_PATH.exists():
            _open_set = torch.load (OPEN_SET_PATH, map_location = 'cpu', weights_only = True)
        else:
            _open_set = {}
    return _open_set or None

def head_probabilities (embedding: torch.Tensor, head: dict):
    '''Softmax over scale * (embedding W^T + b). embedding is one L2-normalised CLIP vector.'''
    logits = head['scale'] * (embedding @ head['weight'].T + head['bias'])
    return torch.softmax (logits, dim = -1)

def get_model():
    '''
    This function is simply to fetch the DL model
    '''
    if model is None:
        load_model()
    return model

def ensure_family_model():
    '''
    Make sure a family model is ready: the CLIP head if present, otherwise the EfficientNet.
    Raises RuntimeError when neither can be loaded.
    '''
    if get_head() is not None:
        return
    try:
        get_model()
    except FileNotFoundError as error:
        raise RuntimeError(f'No family model available: {error}') from error

def family_names() -> list[str]:
    '''Family names of the model in use: the CLIP head if loaded, otherwise the EfficientNet.'''
    ensure_family_model()
    head = get_head()
    return list(head['class_names'] if head is not None else class_names)

def predict_family (image: Image.Image):
    '''
    Run only the family classifier. Returns predicted_class, confidence and sorted probabilities.
    '''
    ensure_family_model()
    head = get_head()
    names = head['class_names'] if head is not None else class_names
    rolex_score = None
    if head is not None:
        from src.identify.clip_matcher import get_detector as get_clip
        from src.inference.clip_embed import embed
        with torch.no_grad():
            embedding = torch.tensor (embed ([image], get_clip().model, device)[0]).to(device)
            probabilities = head_probabilities (embedding, head).cpu()
        gate = get_open_set()
        if gate is not None:
            rolex_score = float (torch.softmax (gate['scale'] * embedding.cpu() @ gate['text'].T, dim = 0)[0])
    else:
        transform = build_eval_transform()
        tensor = transform (image).unsqueeze(0).to(device)
        with torch.no_grad():
            logits = model(tensor)
            probabilities = torch.softmax(logits, dim = 1)[0].cpu()

    predicted_index = int (probabilities.argmax().item())
    probabilities = {
        class_name: float (probabilities[index].item())
        for index, class_name in enumerate(names)
    }
    probabilities = dict (
        sorted (
            probabilities.items(),
            key = lambda item: item[1],
            reverse = True,
        )
    )

    predicted_class = names[predicted_index]
    result = {
        'predicted_class': predicted_class,
        'confidence': probabilities[names[predicted_index]],
        'probabilities': probabilities,
    }
    if rolex_score is not None:
        result['rolex_score'] = rolex_score
        result['unknown_watch'] = rolex_score < get_open_set()['threshold']
    return result

def predict_image (image: Image.Image, timings: dict | None = None): 
    '''
    This function is to predict the Rolex model using Deep Learning model. And then, traverse through the variants description of that model to recognize the variant using zero-shot CLIP model. A summary of that data is also provided. 

    * result is first formatted with data output, including 3 tags: predicted_classs, confidence, and prob
    * result is then updaed with variant prediction using CLIP, (using rank_variants function)
    * result is eventually added with a summary of the output, providing concise semantic result instead of data
    '''
    with timed ('classify', timings):
        result = predict_family (image)
    predicted_class = result['predicted_class']

    variants = variants_family(variant_catalog, predicted_class)
    with timed ('variant_match', timings):
        variant_head = get_variant_head()
        if variant_head is not None and variants:
            result.update (rank_variants_head (image, variants, variant_head))
        else:
            result.update (rank_variants(image, variants))
    result['model_name'] = format_model_name(result)
    return result

