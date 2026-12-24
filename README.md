# AI Exterior Renovation System

A web app that helps homeowners plan an exterior renovation before
construction begins. Upload a photo of your house, mark the building
sections, apply renovation materials, preview the redesigned look, and
get a material quantity and cost estimate with a downloadable report.

## Planned workflow

1. Upload a house exterior photo
2. Identify building sections (walls, balcony, pillars, parapet, gate)
3. Select materials for each section
4. Preview the redesigned house
5. Estimate surface areas from a known reference measurement
6. Calculate material quantities and renovation cost
7. Download a PDF report

## Tech stack

- Frontend: React, TypeScript, Tailwind CSS, Konva
- Backend: Python, FastAPI
- Image processing: OpenCV, Pillow, NumPy
- Database: SQLite
- Report: ReportLab

## Project structure

```
ai-exterior-renovation-system/
  frontend/
    src/
      components/
      pages/
      services/
      assets/
    public/
    package.json
  backend/
    app/
      routes/
      services/
      models/
      schemas/
      utils/
    uploads/
    generated/
    reports/
    requirements.txt
  sample_data/
  documentation/
  .gitignore
  README.md
```

## Running the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs will be available at http://localhost:8000/docs and the health
check at http://localhost:8000/api/health.

## Running the frontend

```bash
cd frontend
npm install
npm run dev
```

The app will be available at http://localhost:5173. API calls to `/api`
are proxied to the backend on port 8000 during development.

## Status

Under development. Backend API and frontend shell are in place; the
renovation workflow is being built step by step.
