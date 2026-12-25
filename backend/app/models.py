import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, Float, Integer, Boolean, ForeignKey, JSON, DateTime, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base

def uid(): return str(uuid.uuid4())
def now(): return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    email: Mapped[str | None] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str | None] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(20), default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Project(Base):
    __tablename__ = "projects"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    house_type: Mapped[str] = mapped_column(String(60), default="Independent house")
    location: Mapped[str] = mapped_column(String(160), default="")
    customer: Mapped[str] = mapped_column(String(160), default="")
    status: Mapped[str] = mapped_column(String(24), default="Draft")
    sample: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    images: Mapped[list["ProjectImage"]] = relationship(cascade="all, delete-orphan", back_populates="project", order_by="ProjectImage.created_at")
    regions: Mapped[list["Region"]] = relationship(cascade="all, delete-orphan", back_populates="project")
    measurements: Mapped[list["Measurement"]] = relationship(cascade="all, delete-orphan", back_populates="project")
    designs: Mapped[list["Design"]] = relationship(cascade="all, delete-orphan", back_populates="project", order_by="Design.created_at")
    estimates: Mapped[list["Estimate"]] = relationship(cascade="all, delete-orphan", back_populates="project", order_by="Estimate.created_at")
    reports: Mapped[list["Report"]] = relationship(cascade="all, delete-orphan", back_populates="project")

class ProjectImage(Base):
    __tablename__ = "project_images"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    original: Mapped[str] = mapped_column(Text)
    processed: Mapped[str] = mapped_column(Text)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    project: Mapped[Project] = relationship(back_populates="images")

class Material(Base):
    __tablename__ = "materials"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(60))
    description: Mapped[str] = mapped_column(Text, default="")
    color: Mapped[str] = mapped_column(String(7), default="#b9a48a")
    texture: Mapped[str | None] = mapped_column(Text)
    unit: Mapped[str] = mapped_column(String(24))
    coverage: Mapped[float] = mapped_column(Float, default=1)
    rate: Mapped[float] = mapped_column(Float)
    labour: Mapped[float] = mapped_column(Float)
    wastage: Mapped[float] = mapped_column(Float, default=10)
    available: Mapped[bool] = mapped_column(Boolean, default=True)

class Region(Base):
    __tablename__ = "regions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    image_id: Mapped[str] = mapped_column(ForeignKey("project_images.id", ondelete="CASCADE"))
    label: Mapped[str] = mapped_column(String(80))
    points: Mapped[list] = mapped_column(JSON)
    confirmed: Mapped[bool] = mapped_column(Boolean, default=True)
    project: Mapped[Project] = relationship(back_populates="regions")
    assignment: Mapped["Assignment | None"] = relationship(cascade="all, delete-orphan", uselist=False, back_populates="region")
    measurement: Mapped["Measurement | None"] = relationship(back_populates="region", uselist=False)

class Assignment(Base):
    __tablename__ = "assignments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    region_id: Mapped[str] = mapped_column(ForeignKey("regions.id", ondelete="CASCADE"), unique=True)
    material_id: Mapped[str] = mapped_column(ForeignKey("materials.id"))
    color: Mapped[str | None] = mapped_column(String(7))
    opacity: Mapped[float] = mapped_column(Float, default=0.65)
    region: Mapped[Region] = relationship(back_populates="assignment")
    material: Mapped[Material] = relationship()

class Measurement(Base):
    __tablename__ = "measurements"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    region_id: Mapped[str] = mapped_column(ForeignKey("regions.id", ondelete="CASCADE"), unique=True)
    inputs: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)
    project: Mapped[Project] = relationship(back_populates="measurements")
    region: Mapped[Region] = relationship(back_populates="measurement")

class Design(Base):
    __tablename__ = "designs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    image_id: Mapped[str | None] = mapped_column(ForeignKey("project_images.id", ondelete="SET NULL"))
    path: Mapped[str] = mapped_column(Text)
    method: Mapped[str] = mapped_column(String(30))
    instructions: Mapped[str] = mapped_column(Text, default="")
    selected: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    project: Mapped[Project] = relationship(back_populates="designs")

class Estimate(Base):
    __tablename__ = "estimates"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    settings: Mapped[dict] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    project: Mapped[Project] = relationship(back_populates="estimates")
    items: Mapped[list["EstimateItem"]] = relationship(cascade="all, delete-orphan")

class EstimateItem(Base):
    __tablename__ = "estimate_items"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    estimate_id: Mapped[str] = mapped_column(ForeignKey("estimates.id", ondelete="CASCADE"))
    data: Mapped[dict] = mapped_column(JSON)

class Report(Base):
    __tablename__ = "reports"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"))
    estimate_id: Mapped[str | None] = mapped_column(ForeignKey("estimates.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    project: Mapped[Project] = relationship(back_populates="reports")

class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), default="queued")
    result: Mapped[dict | None] = mapped_column(JSON)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Activity(Base):
    __tablename__ = "activities"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    action: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
