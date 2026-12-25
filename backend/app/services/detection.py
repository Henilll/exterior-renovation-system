"""Text guided architectural detection and local contour refinement."""
import io
import cv2
import numpy as np
from PIL import Image
from fastapi import HTTPException
from .. import config
from .storage import path
from . import vision

LABELS=["Main exterior wall","Side wall","Boundary wall","Parapet wall","Roof edge",
        "Balcony","Pillar","Window glass","Window frame","Window","Front door","Glass door",
        "Door frame","Door","Garage door","Railing","Glass railing","Metal railing",
        "Gate","Gate pillar","Roof slab","Soffit","Sunshade","Facade panel","Wall cladding",
        "Steps","Terrace","Screen grille","Drainpipe"]

def label_for(text):
    t=str(text).lower().strip()
    for label in LABELS:
        if label.lower()==t: return label
    for label in sorted(LABELS,key=len,reverse=True):
        if label.lower() in t: return label
    if "wall" in t: return "Main exterior wall"
    return None

def outline(image, box):
    """Refine a detector box with GrabCut. Coordinates refer to the supplied image."""
    h,w=image.shape[:2]
    if len(box)!=4: return None
    try: x1,y1,x2,y2=[int(float(v)) for v in box]
    except (ValueError,TypeError,OverflowError): return None
    x1=max(1,min(w-2,x1));y1=max(1,min(h-2,y1))
    x2=max(x1+1,min(w-1,x2));y2=max(y1+1,min(h-1,y2))
    if x2-x1<8 or y2-y1<8: return None
    rect=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
    method="bounding box"
    try:
        # Restrict GrabCut to a padded crop around the proposal.
        pad=max(8,round(max(x2-x1,y2-y1)*.08))
        left=max(0,x1-pad);top=max(0,y1-pad)
        right=min(w,x2+pad);bottom=min(h,y2+pad)
        crop=image[top:bottom,left:right]
        mask=np.zeros(crop.shape[:2],np.uint8)
        cv2.grabCut(crop,mask,(x1-left,y1-top,x2-x1,y2-y1),None,None,3,cv2.GC_INIT_WITH_RECT)
        binary=np.where((mask==cv2.GC_FGD)|(mask==cv2.GC_PR_FGD),255,0).astype(np.uint8)
        contours,_=cv2.findContours(binary,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            c=max(contours,key=cv2.contourArea)
            if cv2.contourArea(c)>0.12*(x2-x1)*(y2-y1):
                poly=cv2.approxPolyDP(c,0.006*cv2.arcLength(c,True),True)
                if len(poly)>=3:
                    rect=[(int(p[0][0])+left,int(p[0][1])+top) for p in poly];method="GrabCut contour"
    except cv2.error:
        pass
    return {"points":[[float(x)/max(1,w-1),float(y)/max(1,h-1)] for x,y in rect],"outline_method":method}

def proposals_from_detections(image, detections):
    out=[];seen=[]
    for d in detections[:60]:
        label=label_for(d.get("label",""))
        box=d.get("bbox")
        if not label or not isinstance(box,list) or len(box)!=4: continue
        try:
            x1,y1,x2,y2=map(float,box)
            if not all(np.isfinite([x1,y1,x2,y2])) or x2<=x1 or y2<=y1: continue
            score=float(d.get("confidence",0))
            if not np.isfinite(score) or score<.25: continue
        except (ValueError,TypeError): continue
        duplicate=False
        for lab,(a,b,c,e) in seen:
            if lab!=label: continue
            inter=max(0,min(x2,c)-max(x1,a))*max(0,min(y2,e)-max(y1,b))
            union=(x2-x1)*(y2-y1)+(c-a)*(e-b)-inter
            if union and inter/union>.7: duplicate=True
        if duplicate: continue
        shape=outline(image,box)
        if shape:
            seen.append((label,(x1,y1,x2,y2)))
            out.append({**shape,"label":label,"confidence":round(min(score,1),3)})
    return out

def detect_vision(image):
    with Image.open(path(image.processed)) as opened:
        im = opened.convert("RGB")
    im.thumbnail((1200, 1200))
    frame = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    prompt = ("Identify visible exterior building components in this photo. Return JSON only as an array "
              "of objects with label and box. Allowed labels: " + ", ".join(LABELS) +
              ". Each box is [ymin, xmin, ymax, xmax] in coordinates normalized from 0 to 1000. "
              "Give separate boxes for each visible window, door, pillar and railing. Include main "
              "walls, balconies, parapets, gates and roof edges when visible. Omit uncertain or "
              "occluded components. Avoid duplicate boxes for the same surface. Keep wall boxes "
              "separate from openings where possible. Do not include trees, sky or neighboring buildings.")
    entries = vision.analyze(im, prompt)
    try:
        if not isinstance(entries, list): raise ValueError()
        h, w = frame.shape[:2]
        detections = []
        for entry in entries[:60]:
            try:
                y1, x1, y2, x2 = [float(v) for v in entry["box"]]
                if not all(np.isfinite([y1, x1, y2, x2])): continue
                if not (0 <= y1 < y2 <= 1000 and 0 <= x1 < x2 <= 1000): continue
                detections.append({"label": entry["label"], "bbox": [x1*w/1000, y1*h/1000, x2*w/1000, y2*h/1000], "confidence": .8})
            except (KeyError, TypeError, ValueError):
                continue
        proposals = proposals_from_detections(frame, detections)
        for proposal in proposals: proposal["confidence"] = None
        return proposals
    except (ValueError, TypeError):
        raise HTTPException(502, "Vision provider returned invalid building outlines. Please retry.")


def detect_local(image):
    if not config.local_detection_ready():
        raise HTTPException(503, "Install backend/requirements-local-ai.txt for offline detection, or configure a free vision provider.")
    from .local_ai import local_detect
    return local_detect(image, LABELS, proposals_from_detections)


def detect(image):
    if config.detection_provider() in ("gemini", "groq"):
        return detect_vision(image)
    return detect_local(image)
