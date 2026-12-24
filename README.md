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
frontend/       React application
backend/        FastAPI application
documentation/  Architecture and design notes
sample_data/    Sample images and material data for testing
```

## Status

Under development. Building the foundation first: backend API and
frontend shell, then the renovation workflow step by step.
