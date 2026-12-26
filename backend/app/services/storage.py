import io
import numpy as np
import uuid
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError
from fastapi import HTTPException
from ..config import DATA, MAX_UPLOAD, VERCEL
from ..db import engine
from sqlalchemy import text
Image.MAX_IMAGE_PIXELS = 40_000_000

def path(name):
    p = (DATA / name).resolve()
    if not p.is_relative_to(DATA): raise HTTPException(400, "Invalid storage path")
    if VERCEL and not p.exists():
        with engine.connect() as connection:
            data = connection.execute(text("SELECT content FROM media_objects WHERE name = :name"), {"name": name}).scalar_one_or_none()
        if data is None: raise HTTPException(404, "Image not found")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return p

def save_bytes(data, suffix):
    name = f"{uuid.uuid4().hex}{suffix}"
    if VERCEL:
        with engine.begin() as connection:
            connection.execute(text("INSERT INTO media_objects (name, content) VALUES (:name, :content)"), {"name": name, "content": data})
    (DATA / name).write_bytes(data)
    return name

def upload(data):
    if len(data) > MAX_UPLOAD: raise HTTPException(413, "Image exceeds the configured size limit")
    try:
        with Image.open(io.BytesIO(data)) as im:
            fmt = im.format
            if fmt not in ("JPEG","PNG","WEBP"): raise HTTPException(415, "Use a JPG, PNG or WebP image")
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            w,h = im.size
            if min(w,h) < 128: raise HTTPException(422, "Use a clearer photo at least 128 pixels per side.")
            probe = np.asarray(im.copy().resize((min(w, 512), min(h, 512))).convert("L"))
            if float(probe.std()) < 3 or np.mean((probe < 5) | (probe > 250)) > .985:
                raise HTTPException(422, "This image has too little visible detail. Upload a well-lit, clear exterior photo.")
            im.thumbnail((1800,1800))
            out = io.BytesIO(); im.save(out, "PNG")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, "Image is corrupted or too large to decode")
    return {"original":save_bytes(data, {"JPEG":".jpg","PNG":".png","WEBP":".webp"}[fmt]),
            "processed":save_bytes(out.getvalue(),".png"),"width":w,"height":h}

def remove(names):
    for n in set(names):
        if not n: continue
        local = (DATA / n).resolve()
        if not local.is_relative_to(DATA): raise HTTPException(400, "Invalid storage path")
        if VERCEL:
            with engine.begin() as connection:
                connection.execute(text("DELETE FROM media_objects WHERE name = :name"), {"name": n})
        local.unlink(missing_ok=True)
