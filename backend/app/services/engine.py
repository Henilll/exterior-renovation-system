"""All dimensions are converted to metres or square metres before calculation."""
import math
from fastapi import HTTPException

LENGTH = {"ft": .3048, "in": .0254, "m": 1, "cm": .01}
AREA = {"sqft": .09290304, "sqm": 1}
def positive(v, name, zero=False):
    try: v = float(v)
    except (ValueError, TypeError): raise HTTPException(422, f"Invalid {name}")
    if not math.isfinite(v) or v < 0 or (not zero and v == 0):
        raise HTTPException(422, f"{name} must be {'nonnegative' if zero else 'positive'}")
    return v

def measure(data, points=None, image_size=None):
    unit = data.get("unit", "ft")
    if unit not in LENGTH: raise HTTPException(422, "Unsupported length unit")
    f = LENGTH[unit]
    mode = data.get("method", "wall")
    width = positive(data.get("width", 0), "width") * f
    height = positive(data.get("height", 0), "height") * f
    gross = width * height
    opening = positive(data.get("openings", 0), "openings", True) * AREA.get(data.get("area_unit", "sqft"), 0)
    length = 0
    note = "Manual dimensions; openings are subtracted from gross area."
    if mode == "pillar":
        gross = positive(data.get("perimeter", 0), "exposed perimeter") * f * height
        note = "Exposed perimeter multiplied by height."
    elif mode == "railing":
        segments = data.get("segments", [])
        if not segments: raise HTTPException(422, "Enter railing segment lengths")
        length = sum(positive(s, "segment") * f for s in segments)
        gross = 0; opening = 0
        note = "Sum of user measured railing segments."
    elif mode == "reference":
        if not points or not image_size: raise HTTPException(422, "Reference requires a region image")
        ref = data.get("reference", {})
        rw = positive(ref.get("width", 0), "reference width") * f
        rh = positive(ref.get("height", 0), "reference height") * f
        box = ref.get("box", [])
        if len(box) != 4 or any(not isinstance(x, (float,int)) or not 0 <= x <= 1 for x in box):
            raise HTTPException(422, "Mark a reference rectangle on the image")
        dx, dy = abs(box[2]-box[0]), abs(box[3]-box[1])
        if dx == 0 or dy == 0: raise HTTPException(422, "Reference rectangle needs nonzero width and height")
        # Polygon and reference use the same normalized coordinate system.
        poly = abs(sum(points[i][0]*points[(i+1)%len(points)][1]-points[(i+1)%len(points)][0]*points[i][1] for i in range(len(points)))) / 2
        gross = poly * rw * rh / (dx * dy)
        note = "Planar, axis-aligned reference assumption. Perspective and other planes require separate measurements."
    elif mode != "wall": raise HTTPException(422, "Unknown measurement method")
    if opening > gross: raise HTTPException(422, "Openings cannot exceed gross area")
    return {"gross_sqm": round(gross,6), "opening_sqm": round(opening,6), "net_sqm": round(gross-opening,6),
            "length_m": round(length,6), "net_sqft": round((gross-opening)/AREA["sqft"],4), "method": mode, "note": note}

def estimate(rows, settings):
    items = []
    overrides = settings.get("overrides", {})
    for region, material, measurement in rows:
        o = overrides.get(region.id, {})
        is_length = material.unit == "rft"
        measured = measurement.result
        length = measured.get("length_m", 0) or measured.get("estimated_width_m", 0)
        area = measured.get("net_sqm", 0) or measured.get("estimated_area_sqm", 0)
        applicable = length / .3048 if is_length else area / .09290304
        if applicable <= 0: raise HTTPException(422, f"Could not estimate dimensions for {region.label}")
        coverage = positive(o.get("coverage", material.coverage), "coverage")
        coats = positive(o.get("coats", 1), "coats")
        if not coats.is_integer(): raise HTTPException(422, "Coats must be a whole number")
        waste = positive(o.get("wastage", material.wastage), "wastage", True)
        if waste > 100: raise HTTPException(422, "Wastage cannot exceed 100%")
        base = applicable * coats / coverage
        raw = base * (1 + waste/100)
        # Litres are fractional; packaged units are purchased in whole units.
        quantity = math.ceil(raw-1e-9) if material.unit in ("box", "unit", "panel") else math.ceil(raw * 100-1e-9) / 100
        quantity = positive(o.get("quantity", quantity), "quantity")
        rate = positive(o.get("rate", material.rate), "material rate", True)
        labour = positive(o.get("labour", material.labour), "labour rate", True)
        mc, lc = round(quantity*rate,2), round(applicable*labour,2)
        items.append({"region_id":region.id,"region":region.label,"material":material.name,"unit":material.unit,
            "applicable":round(applicable,4),"applicable_unit":"rft" if is_length else "sqft","coverage":coverage,
            "coats":int(coats),"wastage":waste,"base":round(base,4),"quantity":quantity,"rate":rate,
            "labour_rate":labour,"material_cost":mc,"labour_cost":lc,"total":round(mc+lc,2),
            "measurement_note":(measured.get("note","") +
                (" Missing dimensions were estimated from the photo scale."
                 if (is_length and not measured.get("length_m")) or
                    (not is_length and not measured.get("net_sqm")) else ""))})
    mat = round(sum(i["material_cost"] for i in items),2)
    lab = round(sum(i["labour_cost"] for i in items),2)
    extra = positive(settings.get("additional",0), "additional cost", True)
    tax_rate = positive(settings.get("tax_rate",0), "tax rate", True)
    if tax_rate > 100: raise HTTPException(422, "Tax cannot exceed 100%")
    subtotal = round(mat+lab+extra,2)
    included = bool(settings.get("tax_included",False))
    tax = round(subtotal*tax_rate/(100+tax_rate) if included else subtotal*tax_rate/100,2)
    return {"items":items,"material_cost":mat,"labour_cost":lab,"additional":extra,"subtotal":subtotal,
            "tax_rate":tax_rate,"tax_included":included,"tax":tax,"total":round(subtotal if included else subtotal+tax,2)}


def polygon_area(points):
    return abs(sum(points[i][0]*points[(i+1)%len(points)][1]
                   - points[(i+1)%len(points)][0]*points[i][1]
                   for i in range(len(points)))) / 2


def automatic_measurements(regions, reference, unit="ft"):
    """Estimate planar areas from a shared reference rectangle."""
    import cv2
    import numpy as np
    if unit not in LENGTH: raise HTTPException(422, "Unsupported length unit")
    box = reference.get("box", [])
    if not isinstance(box,list) or len(box) != 4 or any(not isinstance(v, (int, float)) or not 0 <= v <= 1 for v in box):
        raise HTTPException(422, "Mark two corners of a reference rectangle.")
    dx, dy = abs(box[2]-box[0]), abs(box[3]-box[1])
    if dx < .002 or dy < .002: raise HTTPException(422, "Reference rectangle is too small.")
    rw = positive(reference.get("width"), "reference width") * LENGTH[unit]
    rh = positive(reference.get("height"), "reference height") * LENGTH[unit]
    sx, sy = rw/dx, rh/dy
    # A shared raster computes the union of openings without counting overlaps twice.
    size = 1200
    def raster(points):
        mask = np.zeros((size, size), np.uint8)
        pts = np.array([[round(x*(size-1)), round(y*(size-1))] for x,y in points], np.int32)
        cv2.fillPoly(mask, [pts], 1)
        return mask
    openings = np.zeros((size,size), np.uint8)
    for r in regions:
        label = r.label.lower()
        if any(word in label for word in ("door", "window", "gate")):
            openings |= raster(r.points)
    results = {}
    for r in regions:
        label = r.label.lower()
        gross = polygon_area(r.points) * sx * sy
        cut = 0
        if "wall" in label or "cladding" in label:
            mask = raster(r.points)
            count = int(mask.sum())
            if count: cut = gross * float((mask & openings).sum()) / count
        length = 0
        if "railing" in label or "rail" in label:
            length = (max(p[0] for p in r.points)-min(p[0] for p in r.points)) * sx
        note = ("Approximate planar area using " + reference.get("source", "a supplied reference") +
                ". Perspective and depth can change scale. Verify on site.")
        width = (max(p[0] for p in r.points)-min(p[0] for p in r.points)) * sx
        results[r.id] = {"gross_sqm":round(gross,6), "opening_sqm":round(cut,6),
            "estimated_width_m":round(width,6), "estimated_area_sqm":round(gross-cut,6),
            "net_sqm":round(gross-cut,6), "length_m":round(length,6),
            "net_sqft":round((gross-cut)/AREA["sqft"],4), "method":"auto", "note":note}
    return results
