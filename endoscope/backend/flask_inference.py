"""
Polyp Segmentation Inference Module
SmartEndoscope AI · Cairo University SBES161
============================================
Importable module used by app.py.
Model is loaded ONCE at import time — never on each request.

Exports:
  predict_mask(image_input) -> (binary_mask, overlay_img, confidence)
  encode_to_b64(arr_rgb)    -> base64_str
  MODEL_LOADED : bool
  LOAD_ERROR   : str | None
"""

import os
import json
import numpy as np
import cv2
import base64

# ── Path resolution relative to this file (not cwd) ─────────────────────────
_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL        = None
MODEL_LOADED = False
LOAD_ERROR   = None
IMG_SIZE     = 256
THRESHOLD    = 0.5
MEAN         = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD          = np.array([0.229, 0.224, 0.225], dtype=np.float32)

try:
    # ── Load config ──────────────────────────────────────────────────────────
    _config_path = os.path.join(_DIR, "config.json")
    with open(_config_path) as _f:
        _CFG = json.load(_f)

    IMG_SIZE  = int(_CFG["img_size"])
    THRESHOLD = float(_CFG["threshold"])
    MEAN      = np.array(_CFG["mean"], dtype=np.float32)
    STD       = np.array(_CFG["std"],  dtype=np.float32)

    # ── Set SM framework BEFORE importing TF / segmentation_models ──────────
    os.environ.setdefault("SM_FRAMEWORK", "tf.keras")

    import tensorflow as tf
    import segmentation_models as sm
    sm.set_framework("tf.keras")

    def _dummy_loss(y_true, y_pred):
        return tf.reduce_mean(y_pred)

    _model_path = os.path.join(_DIR, _CFG["model_file"])
    print(f"[AI] Loading polyp segmentation model: {_model_path}")
    MODEL = tf.keras.models.load_model(
        _model_path,
        custom_objects={"bce_dice_loss": _dummy_loss},
        compile=False,
    )
    MODEL_LOADED = True
    print(f"[AI] Model loaded OK — input {MODEL.input_shape}  output {MODEL.output_shape}")

except Exception as _e:
    LOAD_ERROR = str(_e)
    print(f"[AI] WARNING: Model not loaded — {_e}")
    print("[AI] The /ai/predict endpoint will return an error until the model is available.")


# ── Public inference function ─────────────────────────────────────────────────

def predict_mask(image_input):
    """
    Run polyp segmentation inference.

    Args:
        image_input : np.ndarray (H, W, 3) uint8 RGB  —or—  str file path
    Returns:
        binary_mask  : np.ndarray (256, 256) float32  values 0.0 or 1.0
        overlay_img  : np.ndarray (256, 256, 3) uint8  RGB with green overlay
        confidence   : float  0.0 – 1.0
    Raises:
        RuntimeError if model is not loaded
        ValueError   if image cannot be decoded
    """
    if not MODEL_LOADED:
        raise RuntimeError(LOAD_ERROR or "Model not loaded")

    if isinstance(image_input, str):
        img_bgr = cv2.imread(image_input)
        if img_bgr is None:
            raise ValueError(f"Cannot read image file: {image_input}")
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    else:
        img_rgb = np.array(image_input, dtype=np.uint8)

    img_resized = cv2.resize(img_rgb, (IMG_SIZE, IMG_SIZE), interpolation=cv2.INTER_LINEAR)
    img_float   = img_resized.astype(np.float32) / 255.0
    img_norm    = (img_float - MEAN) / STD
    img_batch   = np.expand_dims(img_norm, axis=0)

    prob_map    = MODEL.predict(img_batch, verbose=0)[0, :, :, 0]
    binary_mask = (prob_map > THRESHOLD).astype(np.float32)

    if binary_mask.sum() > 0:
        confidence = float(prob_map[binary_mask > 0].mean())
    else:
        confidence = float(prob_map.max())

    # Build green overlay with contour
    overlay = img_resized.copy().astype(np.float32) / 255.0
    green   = np.zeros_like(overlay)
    green[:, :, 1] = binary_mask
    overlay = (np.clip(overlay * 0.6 + green * 0.4, 0, 1) * 255).astype(np.uint8)
    contours, _ = cv2.findContours(
        (binary_mask * 255).astype(np.uint8),
        cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    cv2.drawContours(overlay, contours, -1, (0, 255, 0), 2)

    return binary_mask, overlay, confidence


def encode_to_b64(arr_rgb):
    """Encode an RGB numpy array (H, W, 3) uint8 as a base64-encoded PNG string."""
    arr_bgr = cv2.cvtColor(arr_rgb, cv2.COLOR_RGB2BGR)
    _, buf   = cv2.imencode(".png", arr_bgr)
    return base64.b64encode(buf).decode("utf-8")
