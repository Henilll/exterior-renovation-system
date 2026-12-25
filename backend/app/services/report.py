import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from .storage import path

def generate(project, estimate):
    out=io.BytesIO()
    doc=SimpleDocTemplate(out,pagesize=A4,rightMargin=19*mm,leftMargin=19*mm,topMargin=22*mm,bottomMargin=22*mm)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name="StudioTitle",parent=styles["Title"],fontSize=25,leading=30,textColor=colors.HexColor("#162740"),alignment=TA_LEFT))
    styles.add(ParagraphStyle(name="SmallStudio",parent=styles["BodyText"],fontSize=9,leading=13))
    def p(t,style="SmallStudio"): return Paragraph(escape(str(t)),styles[style])
    story=[p("FACADE STUDIO","Heading3"),p("Renovation cost report","StudioTitle"),
        p(f"Generated {datetime.now(timezone.utc):%d %b %Y} (UTC)"),Spacer(1,12),
        p(project.name,"Heading2"),p(f"Location: {project.location or 'Not specified'} | House type: {project.house_type}"),
        p(f"Customer: {project.customer or 'Not specified'} | Status: {project.status}"),p(project.description),Spacer(1,12)]
    def photo(name,width=165,height=85):
        im=Image(str(path(name))); im._restrictSize(width*mm,height*mm); return im
    selected=next((d for d in project.designs if d.selected),None)
    if not selected and project.designs:
        selected=next((d for d in reversed(project.designs) if d.method=="live"),project.designs[-1])
    original=next((i for i in project.images if selected and i.id==selected.image_id),None)
    if not original and project.images: original=project.images[-1]
    if original and selected:
        comparison=Table([[p("Original photograph","Heading3"),p("Renovated preview","Heading3")],
                          [photo(original.processed,77,65),photo(selected.path,77,65)]],
                         colWidths=[81*mm,81*mm],hAlign="LEFT")
        comparison.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),
            ("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4)]))
        story.extend([comparison,Spacer(1,12)])
    elif original:
        story.extend([p("Original photograph","Heading2"),photo(original.processed)])
    story.extend([p("Measurements and materials","Heading2")])
    for r in project.regions:
        m=r.measurement
        story.append(p(f"{r.label} | {r.assignment.material.name if r.assignment else 'Unassigned'}"))
        if m:
            story.append(p(f"Gross {m.result['gross_sqm']:.2f} m2; openings {m.result['opening_sqm']:.2f} m2; net {m.result['net_sqft']:.2f} sq ft; length {m.result['length_m']:.2f} m."))
            inputs=m.inputs
            if inputs.get("method") in ("wall","pillar"):
                story.append(p(f"Dimensions: {inputs.get('width')} × {inputs.get('height')} {inputs.get('unit')}; openings {inputs.get('openings',0)} {inputs.get('area_unit','sqft')}."))
            story.append(p(m.result["note"]))
    story.append(p("Cost breakdown","Heading2"))
    rows=[[p(x) for x in ["Region / material","Quantity","Material INR","Labour INR"]]]
    for i in estimate.result["items"]:
        rows.append([p(i["region"]+" / "+i["material"]),p(f"{i['quantity']} {i['unit']}"),
                     p(f"{i['material_cost']:,.2f}"),p(f"{i['labour_cost']:,.2f}")])
    table=Table(rows,colWidths=[61*mm,32*mm,34*mm,34*mm],repeatRows=1,hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e6edf5")),("VALIGN",(0,0),(-1,-1),"TOP"),
        ("LINEBELOW",(0,0),(-1,0),1,colors.HexColor("#6480a3")),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
    story.extend([Spacer(1,8),table,Spacer(1,10)])
    for i in estimate.result["items"]:
        story.append(p(f"{i['region']}: {i['applicable']} {i['applicable_unit']}, coverage {i['coverage']}, {i['coats']} coats, {i['wastage']}% wastage; rates INR {i['rate']} / INR {i['labour_rate']}."))
    categories={r.id:r.assignment.material.category for r in project.regions if r.assignment}
    totals={}
    for item in estimate.result["items"]:
        category=categories.get(item["region_id"],"Other")
        row=totals.setdefault(category,{"material":0,"labour":0})
        row["material"]+=item["material_cost"];row["labour"]+=item["labour_cost"]
    if totals:
        story.append(p("Cost by category","Heading2"))
        category_rows=[[p(x) for x in ["Category","Material INR","Labour INR","Total INR"]]]
        for name,row in sorted(totals.items()):
            category_rows.append([p(name),p(f"{row['material']:,.2f}"),p(f"{row['labour']:,.2f}"),
                                  p(f"{row['material']+row['labour']:,.2f}")])
        category_table=Table(category_rows,colWidths=[52*mm,37*mm,37*mm,35*mm],repeatRows=1,hAlign="LEFT")
        category_table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e6edf5")),
            ("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
        story.extend([category_table,Spacer(1,10)])
    e=estimate.result
    for label,key in [("Materials","material_cost"),("Labour","labour_cost"),("Additional","additional"),("Subtotal","subtotal"),("Tax","tax"),("Grand total","total")]:
        story.append(p(f"{label}: INR {e[key]:,.2f}","Heading3" if key=="total" else "SmallStudio"))
    story.extend([p("Assumptions and limitations","Heading2"),
        p(f"Tax rate {e['tax_rate']}%; {'included in' if e['tax_included'] else 'added to'} subtotal. Rates are user configurable and illustrative. Measurements are based on supplied dimensions. Visual previews are conceptual and are not construction drawings. Verify quantities on site.")])
    def footer(canvas,doc):
        canvas.setFont("Helvetica",8);canvas.setFillColor(colors.HexColor("#64748b"))
        canvas.drawString(19*mm,12*mm,"Facade Studio | Renovation estimate")
        canvas.drawRightString(191*mm,12*mm,f"Page {doc.page}")
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return out.getvalue()
