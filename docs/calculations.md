# Calculation methodology

All lengths are converted to metres internally and areas to square metres. Display and catalogue coverage use square feet or running feet. One square foot is 0.09290304 m².

- Wall gross area = width × height. Net area = gross − total openings.
- Pillar gross area = exposed perimeter × height.
- Railing length = sum of measured segments.
- Planar reference = normalized polygon area × real reference width × real reference height / normalized reference rectangle area. This assumes an axis aligned, coplanar reference; it does not correct perspective.
- Base quantity = applicable area (sq ft) or length (running ft) × coats / coverage per purchase unit.
- Final quantity = base × (1 + wastage / 100). Boxes, units and panels round up to whole units; other units round up to two decimals.
- Material cost = quantity × material rate. Labour cost = applicable area or length × labour rate.
- Subtotal = material + labour + additional charges. Tax is added unless marked included; for included tax, the tax component is subtotal × rate / (100 + rate).
- Currency amounts round to two decimals. A user quantity override replaces the calculated purchase quantity.

The same persisted backend result feeds the web estimate and PDF. A report is refused if the saved estimate no longer matches current inputs or catalogue rates.


## Automatic area estimates

A confirmed door supplies an assumed 3 × 7 ft reference, or the user can mark a known rectangle and enter its dimensions. The polygon area is scaled by the reference width and height in normalized image coordinates. Door, window and gate overlaps are subtracted from wall areas using a union mask. Railing lengths use the horizontal extent of the outline. Measurements are approximate and assume a shared, axis-aligned plane. Perspective and different depths require separate references or manual measurements. Existing manual measurements are preserved unless explicitly replaced. Editing outlines updates automatic measurements.


When no reference is supplied, automatic costing prefers a 3 × 7 ft door, then a 4 × 4 ft window, then a 30 × 12 ft wall, and finally a 30 × 20 ft image extent. Length-priced materials use the measured width when available or the scaled horizontal extent. These assumptions are displayed with estimate items and should be checked on site.
