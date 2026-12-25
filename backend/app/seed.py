from pathlib import Path
from .config import ROOT
from .models import Material, Project, ProjectImage, Region, Assignment, Measurement, Estimate, EstimateItem, Activity
from .services import storage, engine

CATALOGUE = [
 ("Weatherproof Sand","Exterior paint","Warm sand weatherproof exterior emulsion","#c5af91","L",100,480,18,10),
 ("Silver Limestone","Stone cladding","Natural split-face limestone","#a5a29a","box",10,850,95,12),
 ("Charcoal Matte","Metal railing","Matte charcoal protective metal finish","#43474b","rft",1,780,120,5),
 ("Ivory Texture","Texture finish","Fine grain ivory textured finish","#e0d4bf","box",20,950,45,10),
 ("Porcelain Stone","Wall tiles","Exterior grade porcelain tiles","#b1a493","box",12,720,65,10),
 ("Clear Glass","Glass railing","Clear laminated glass railing system","#b7d3d8","rft",1,2100,350,5),
 ("Linear Oak","Decorative panels","Warm linear architectural panels","#9e7149","panel",8,1200,110,10),
 ("Teak Finish","Exterior wood finish","Exterior timber appearance coating","#90603c","L",90,650,35,10),
 ("Seal Guard","Waterproof coating","Flexible waterproof protective coating","#b8bcb7","L",80,390,22,10),
]
# Illustrative INR rates. Coverage is per purchase unit in sq ft or running ft.
CATALOGUE += [
 ("Acrylic Pearl","Exterior paint","Smooth UV-resistant acrylic finish","#e8dfd0","L",100,520,20,10),
 ("Silicone Slate","Exterior paint","Water-repellent silicone facade coating","#68737d","L",95,690,25,10),
 ("Limewash Cream","Exterior paint","Breathable matte limewash for compatible masonry","#eee0c2","L",80,580,28,12),
 ("Terracotta Render","Texture finish","Fine textured exterior render","#bd7054","box",20,920,55,12),
 ("Pebble Dash","Texture finish","Coarse aggregate textured finish","#9f9585","box",18,780,60,12),
 ("Granite Black","Stone cladding","Polished dark granite cladding","#34383c","box",10,1350,110,12),
 ("Sandstone Ochre","Stone cladding","Warm natural sandstone cladding","#c69461","box",10,980,100,15),
 ("Slate Graphite","Stone cladding","Layered charcoal slate facing","#53595e","box",10,1120,105,12),
 ("Marble White","Stone cladding","White veined marble facing","#e2ddd4","box",10,1750,140,15),
 ("Ceramic Brick","Wall tiles","Exterior brick-look ceramic tiles","#a85b42","box",12,660,70,12),
 ("Porcelain Basalt","Wall tiles","Matte exterior porcelain tiles","#60656a","box",12,840,75,10),
 ("Terracotta Tile","Wall tiles","Fired clay facade tiles","#b96a45","box",12,780,75,15),
 ("Oak HPL","Decorative panels","Exterior high-pressure laminate wood-look panels","#a8794d","panel",8,1450,120,10),
 ("Aluminium Silver","Decorative panels","Powder-coated aluminium composite panels","#aeb4bb","panel",8,1320,105,10),
 ("Fibre Cement","Decorative panels","Weather-resistant fibre cement board","#929898","panel",8,990,100,10),
 ("Corten Finish","Decorative panels","Weathered steel appearance facade panel","#945638","panel",8,1580,125,12),
 ("Clear Float Glass","Window glass","Clear architectural window glazing","#b8d7de","unit",1,380,85,8),
 ("Solar Low-E Glass","Window glass","Solar-control low emissivity glazing","#91b6bd","unit",1,620,95,8),
 ("Frosted Glass","Window glass","Translucent privacy glazing","#d0dfe0","unit",1,460,90,8),
 ("Tinted Bronze Glass","Window glass","Bronze tinted architectural glazing","#967d62","unit",1,490,90,8),
 ("Laminated Safety Glass","Window glass","Laminated safety glazing for specified openings","#b6cbd1","unit",1,720,110,8),
 ("Oak Entry Door","Door finish","Exterior oak-look entry door finish","#976640","unit",20,3600,130,10),
 ("Steel Entry Door","Door finish","Powder-coated steel entrance door","#515760","unit",20,4200,150,8),
 ("Teak Door","Door finish","Natural teak exterior door finish","#805337","unit",20,5800,160,10),
 ("WPC Door","Door finish","Weather-resistant wood polymer door","#a78361","unit",20,3400,135,8),
 ("Frameless Glass Rail","Glass railing","Clear frameless laminated glass railing","#c2dce2","rft",1,2850,390,5),
 ("Bronze Glass Rail","Glass railing","Bronze tinted laminated glass railing","#9c8270","rft",1,2500,360,5),
 ("Stainless Steel Rail","Metal railing","Brushed stainless steel railing","#a8adb2","rft",1,1150,150,5),
 ("Wrought Iron Rail","Metal railing","Decorative painted iron railing","#303438","rft",1,920,135,7),
 ("Aluminium Rail","Metal railing","Powder-coated aluminium railing","#59616a","rft",1,850,120,5),
 ("Charcoal Gate","Gate finish","Powder-coated metal gate surface","#44474b","unit",10,1450,140,8),
 ("Timber Gate","Gate finish","Timber-look exterior gate panels","#876344","unit",10,1640,150,10),
 ("Roof Membrane","Waterproof coating","Flexible exterior roof waterproofing","#8d9297","L",65,560,35,12),
 ("Concrete Sealer","Waterproof coating","Penetrating concrete protective sealer","#a5aaa8","L",90,440,26,10),
 ("Natural Concrete","Texture finish","Exposed concrete appearance finish","#93958f","box",20,850,52,10),
]
def seed_catalogue(s):
    existing={m.name for m in s.query(Material).filter_by(owner_id=None).all()}
    for name,cat,desc,color,unit,cov,rate,lab,waste in CATALOGUE:
        if name in existing: continue
        s.add(Material(name=name,category=cat,description=desc,color=color,unit=unit,coverage=cov,rate=rate,labour=lab,wastage=waste))
    s.commit()

def sample_project(s,user):
    data=(ROOT/"sample-data"/"modern-residence.jpg").read_bytes()
    info=storage.upload(data)
    p=Project(user_id=user.id,name="Modern Residence",description="Illustrative exterior renovation study. Sample dimensions and rates are for demonstration.",location="Ahmedabad, India",house_type="Independent house",status="In progress",sample=True)
    s.add(p);s.flush()
    im=ProjectImage(project_id=p.id,**info);s.add(im);s.flush()
    mat=s.query(Material).filter_by(name="Weatherproof Sand",owner_id=None).one()
    r=Region(project_id=p.id,image_id=im.id,label="Main exterior wall",points=[[.39,.48],[.51,.49],[.51,.64],[.39,.64]],confirmed=True)
    s.add(r);s.flush()
    r.assignment=Assignment(material_id=mat.id)
    inp={"method":"wall","unit":"ft","area_unit":"sqft","width":20,"height":10,"openings":41}
    m=Measurement(project_id=p.id,region_id=r.id,inputs=inp,result=engine.measure(inp));s.add(m);s.flush()
    result=engine.estimate([(r,mat,m)],{})
    e=Estimate(project_id=p.id,settings={},result=result,items=[EstimateItem(data=i) for i in result["items"]]);s.add(e)
    s.add(Activity(project_id=p.id,action="Sample project created"))
    s.commit()
