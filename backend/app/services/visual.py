import base64
import io
import time
import cv2
import httpx
import numpy as np
from PIL import Image, ImageDraw
from fastapi import HTTPException
from .. import config
from .storage import path, save_bytes

def mask_for(shape, points):
    h,w = shape[:2]
    mask = np.zeros((h,w), dtype=np.uint8)
    pts = np.array([[round(x*(w-1)),round(y*(h-1))] for x,y in points], np.int32)
    cv2.fillPoly(mask,[pts],255)
    return mask

def surface_pattern(shape, category):
    """Generate repeatable finish detail in image coordinates."""
    h, w = shape[:2]
    y, x = np.indices((h, w))
    cat = category.lower()
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 1, (h, w)).astype(np.float32)
    detail = noise * .018
    if "stone" in cat or "tile" in cat:
        row_height = 28 if "stone" in cat else 44
        width = 70 if "stone" in cat else 44
        offset = (y // row_height % 2) * (width // 2) if "stone" in cat else 0
        joints = (y % row_height < 2) | ((x + offset) % width < 2)
        blocks = rng.uniform(-.09, .09, (h//row_height+1, (w+width)//width+1))
        detail += blocks[y//row_height, (x+offset)//width]
        detail[joints] -= .25
    elif "panel" in cat or "wood" in cat:
        detail += .055 * np.sin(x * .8 + np.sin(y * .035))
        detail[x % 24 < 2] -= .22
    elif "glass" in cat:
        detail += .10 * np.sin((x + y * .7) / 65)
    elif "texture" in cat:
        detail += noise * .045
    return np.clip(1 + detail, .55, 1.3)


def simulation(image, regions):
    img = cv2.imread(str(path(image.processed)))
    if img is None: raise HTTPException(500,"Stored image could not be read")
    out = img.astype(np.float32)
    for region in regions:
        a = region.assignment
        if not a: continue
        color = a.color or a.material.color
        rgb = tuple(int(color[i:i+2],16) for i in (1,3,5))
        mask = mask_for(img.shape, region.points).astype(np.float32)/255
        # Preserve luminance and surface detail in the selected pixels.
        lum = cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
        tint = np.array(rgb[::-1],dtype=np.float32)[None,None,:] * (0.45 + 0.8*lum[:,:,None])
        tint = tint * surface_pattern(img.shape, a.material.category)[:,:,None]
        if a.material.texture:
            tex = cv2.imread(str(path(a.material.texture)))
            if tex is not None:
                tex = cv2.resize(tex,(128,128))
                tiled = np.tile(tex,((img.shape[0]+127)//128,(img.shape[1]+127)//128,1))[:img.shape[0],:img.shape[1]]
                tint = tint*.55 + tiled.astype(np.float32)*.45
        alpha = mask[:,:,None]*a.opacity
        out = out*(1-alpha)+tint*alpha
    ok, buf = cv2.imencode(".png",np.clip(out,0,255).astype(np.uint8))
    if not ok: raise HTTPException(500,"Could not encode simulation")
    return save_bytes(buf.tobytes(),".png")

def ai_edit(image, regions, instructions):
    if config.LOCAL_INPAINT:
        from .local_ai import local_inpaint
        return local_inpaint(image, regions, instructions)
    # The default preview is a fully local material rendering.
    return simulation(image, regions)


def segment(image):
    if not config.local_detection_ready():
        raise HTTPException(503, "Local SAM is not configured. Install backend/requirements-local-ai.txt or draw regions manually.")
    from .local_ai import local_segment
    return local_segment(image)
