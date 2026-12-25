# Architecture

```mermaid
flowchart LR
  UI[React workspace] -->|JSON / multipart, session cookie| API[FastAPI]
  API --> DB[(SQLAlchemy / SQLite or PostgreSQL)]
  API --> Store[Local image storage]
  API --> Jobs[Background image jobs]
  Jobs --> Overlay[OpenCV simulation]
  Jobs --> Vision[Optional Gemini or Groq vision]
  Jobs --> Local[Optional local detection and inpainting]
  Jobs --> SAM[Optional local SAM]
  API --> Engine[Measurement and cost services]
  Engine --> DB
  API --> PDF[ReportLab PDF]
```

The browser uses React Router, TanStack Query, Zustand, Axios and Konva. The API owns authentication, validation and all calculations. Images are stored as files; database records hold generated names and ownership links. Background tasks persist their status and results in the jobs table. The local storage interface in `services/storage.py` is the boundary for a future object storage adapter.

## Data model

Users own projects and custom materials. A project has photographs, regions, measurements, designs, estimates and reports. Each region refers to its source photograph and has at most one assignment and measurement. An assignment refers to a catalogue material. Each estimate contains a settings snapshot, calculated totals and individual estimate items. Reports refer to the estimate used at download time. Jobs and activity entries belong to projects. Design versions also retain their source photograph ID. Foreign keys cascade project deletion; material deletion is blocked while assigned.

The initial Alembic revision creates the schema. Development also bootstraps missing tables for convenience. Use Alembic for all schema changes and before starting production.
