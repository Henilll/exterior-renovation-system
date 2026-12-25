"""Optional, lazily loaded local models. No paid API calls are made here."""
from functools import lru_cache
import threading
import cv2
import numpy as np
from PIL import Image
from fastapi import HTTPException
from .. import config
from .storage import path, save_bytes
import io

_lock = threading.Lock()


def device():
    import torch
    if torch.cuda.is_available(): return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available(): return "mps"
    return "cpu"


@lru_cache(maxsize=1)
def detector():
    from transformers import pipeline
    return pipeline("zero-shot-object-detection", model="google/owlv2-base-patch16-ensemble", device=device())


def local_detect(image, labels, refine):
    try:
        with Image.open(path(image.processed)) as opened:
            im = opened.convert("RGB")
        im.thumbnail((1200, 1200))
        queries = [label.lower() for label in labels]
        with _lock:
            results = detector()(im, candidate_labels=queries, threshold=0.12)
        detections = []
        for item in results:
            box = item["box"]
            detections.append({"label": item["label"], "confidence": max(.25, float(item["score"])),
                "bbox": [box["xmin"], box["ymin"], box["xmax"], box["ymax"]]})
        frame = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
        return refine(frame, detections)
    except Exception:
        raise HTTPException(503, "Local detection could not load or run. Check installed dependencies, model download and available memory.")


@lru_cache(maxsize=1)
def sam():
    from transformers import pipeline
    return pipeline("mask-generation", model="facebook/sam-vit-base", device=device())


def local_segment(image):
    try:
        with Image.open(path(image.processed)) as opened:
            im = opened.convert("RGB")
        im.thumbnail((768, 768))
        with _lock:
            masks = sam()(im, points_per_batch=16)["masks"]
        proposals = []
        h, w = im.height, im.width
        for mask in masks[:80]:
            arr = np.asarray(mask).astype(np.uint8).squeeze()
            if arr.ndim != 2: continue
            contours, _ = cv2.findContours(arr, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours: continue
            c = max(contours, key=cv2.contourArea)
            if cv2.contourArea(c) < 100: continue
            poly = cv2.approxPolyDP(c, .004 * cv2.arcLength(c, True), True)
            if len(poly) >= 3:
                proposals.append([[float(p[0][0])/max(w-1, 1), float(p[0][1])/max(h-1, 1)] for p in poly])
        return proposals
    except Exception:
        raise HTTPException(503, "Local SAM could not run. Check model downloads and available memory.")


@lru_cache(maxsize=1)
def inpainter():
    import torch
    from diffusers import AutoPipelineForInpainting
    target = device()
    dtype = torch.float16 if target == "cuda" else torch.float32
    return AutoPipelineForInpainting.from_pretrained(config.LOCAL_INPAINT_MODEL, torch_dtype=dtype).to(target)


def local_inpaint(image, regions, instructions):
    from .visual import mask_for
    try:
        with Image.open(path(image.processed)) as opened:
            original = opened.convert("RGB")
        w, h = original.size
        union = np.zeros((h, w), np.uint8)
        details = []
        for region in regions:
            union = cv2.bitwise_or(union, mask_for((h, w), region.points))
            a = region.assignment
            details.append(f"{region.label} finished with {a.material.name}, {a.color or a.material.color}")
        scale = min(1, 768/max(w, h))
        size = (max(64, int(w*scale)//8*8), max(64, int(h*scale)//8*8))
        mask = Image.fromarray(union)
        prompt = ("Photorealistic architectural exterior renovation, preserve the same house and camera view, "
                  + ", ".join(details) + ". " + instructions)
        with _lock:
            result = inpainter()(prompt=prompt, image=original.resize(size),
                mask_image=mask.resize(size, Image.Resampling.NEAREST),
                num_inference_steps=25, guidance_scale=7.5).images[0]
        result = result.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        output = Image.composite(result, original, mask)
        buf = io.BytesIO()
        output.save(buf, "PNG")
        return save_bytes(buf.getvalue(), ".png")
    except Exception:
        raise HTTPException(503, "Local image generation could not run. Check model downloads, dependencies and memory, or use material simulation.")
