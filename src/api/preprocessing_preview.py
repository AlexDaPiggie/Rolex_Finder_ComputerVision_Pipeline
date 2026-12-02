"""Serialize optional preprocessing previews for the standard Rolex API."""
import base64
from io import BytesIO

from PIL import Image
from src.detection.watch_cropper import bracelet_edge_overlay


def encode_data_url (image: Image.Image, max_side: int = 520, quality: int = 82, png: bool = False):
    '''
    Shrink an image and return it as a data URL, so the front end can show it without a second request
    '''
    preview = image.copy()
    preview.thumbnail ((max_side, max_side))
    buffer = BytesIO()
    if png:
        preview.convert ('RGBA').save (buffer, format = 'PNG', optimize = True)
        mime = 'image/png'
    else:
        preview.convert ('RGB').save (buffer, format = 'JPEG', quality = quality)
        mime = 'image/jpeg'
    return f"data:{mime};base64,{base64.b64encode (buffer.getvalue()).decode ('ascii')}"

def build_steps (original: Image.Image, stages: dict, crop_info: dict):
    '''
    Describe what the pipeline did at each preprocessing step (detect, straighten, isolate the dial),
    with a small picture of each result. The front end plays these back while showing the answer.
    Returns None when there is nothing to show, so a failure here never breaks a prediction.
    '''
    if not stages:
        return None
    try:
        alignment = crop_info.get ('alignment', {})
        dial = crop_info.get ('dial_crop', {})
        return {
            'original_size': list (original.size),
            'detect': {
                'box': crop_info.get ('box'),
                'score': crop_info.get ('score'),
            },
            'alignment': {
                'applied': alignment.get ('alignment_applied', False),
                'rotation_degrees': alignment.get ('rotation_degrees', 0),
                'axis_angle_degrees': alignment.get ('bracelet_axis_angle_degrees'),
                'axis_confidence': alignment.get ('bracelet_axis_confidence'),
                'reason': alignment.get ('reason'),
            },
            'dial': {
                'used': dial.get ('dial_crop_used', False),
                'score': dial.get ('score'),
                'center_distance_ratio': dial.get ('center_distance_ratio'),
                'aspect_ratio': dial.get ('aspect_ratio'),
                'reason': dial.get ('reason'),
            },
            'images': {
                'crop': encode_data_url (stages['crop']),
                'edges': encode_data_url (bracelet_edge_overlay (stages['crop']), png = True),
                'aligned': encode_data_url (stages['aligned']),
                'dial': encode_data_url (stages['dial']),
            },
        }
    except Exception:
        return None

