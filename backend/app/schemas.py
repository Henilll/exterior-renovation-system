from typing import Literal
from pydantic import BaseModel, Field, field_validator

class Credentials(BaseModel):
    email: str = Field(min_length=5,max_length=254)
    password: str = Field(min_length=8,max_length=128)
    name: str = Field(default="",max_length=100)
    @field_validator("email")
    @classmethod
    def email_format(cls,v):
        v=v.strip().lower()
        if "@" not in v or "." not in v.rsplit("@",1)[-1]: raise ValueError("Invalid email")
        return v

class ProjectInput(BaseModel):
    name: str = Field(min_length=1,max_length=160)
    description: str = Field(default="",max_length=4000)
    house_type: str = Field(default="Independent house",max_length=60)
    location: str = Field(default="",max_length=160)
    customer: str = Field(default="",max_length=160)
    status: Literal["Draft","In progress","Completed"] = "Draft"

class RegionInput(BaseModel):
    image_id: str
    label: str = Field(min_length=1,max_length=80)
    points: list[tuple[float,float]] = Field(min_length=3,max_length=500)
    confirmed: bool = True
    @field_validator("points")
    @classmethod
    def valid_points(cls,v):
        if any(not (0<=x<=1 and 0<=y<=1) for x,y in v): raise ValueError("Coordinates must be normalized")
        area=abs(sum(v[i][0]*v[(i+1)%len(v)][1]-v[(i+1)%len(v)][0]*v[i][1] for i in range(len(v))))
        if area<0.000001: raise ValueError("Polygon must have nonzero area")
        return v

class MaterialInput(BaseModel):
    name: str = Field(min_length=1,max_length=120)
    category: str = Field(min_length=1,max_length=60)
    description: str = Field(default="",max_length=2000)
    color: str = Field(default="#b9a48a",pattern=r"^#[0-9a-fA-F]{6}$")
    unit: Literal["L","box","unit","panel","rft","kg"]
    coverage: float = Field(gt=0,le=100000)
    rate: float = Field(ge=0,le=100000000)
    labour: float = Field(ge=0,le=1000000)
    wastage: float = Field(default=10,ge=0,le=100)
    available: bool = True

class AssignmentInput(BaseModel):
    material_id: str
    color: str | None = Field(default=None,pattern=r"^#[0-9a-fA-F]{6}$")
    opacity: float = Field(default=.65,ge=0,le=1)

class MeasurementInput(BaseModel):
    region_id: str
    method: Literal["wall","pillar","railing","reference"] = "wall"
    unit: Literal["ft","in","m","cm"] = "ft"
    area_unit: Literal["sqft","sqm"] = "sqft"
    width: float = 1
    height: float = 1
    openings: float = 0
    perimeter: float = 0
    segments: list[float] = []
    reference: dict = {}

class EstimateInput(BaseModel):
    additional: float = Field(default=0,ge=0)
    tax_rate: float = Field(default=0,ge=0,le=100)
    tax_included: bool = False
    overrides: dict = {}

class DesignInput(BaseModel):
    image_id: str | None = None
    method: Literal["simulation","ai"] = "simulation"
    instructions: str = Field(default="",max_length=3000)

class DetectionRequest(BaseModel):
    image_id: str

class DetectionDecision(BaseModel):
    indices: list[int] = Field(min_length=1,max_length=60)
    overrides: dict[int, dict] = Field(default_factory=dict)


class AutoMeasureInput(BaseModel):
    image_id: str
    unit: Literal["ft", "in", "m", "cm"] = "ft"
    reference: dict | None = None
    overwrite: bool = False
