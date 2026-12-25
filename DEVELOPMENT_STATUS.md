# Development status

## Completed

- FastAPI, SQLAlchemy and Alembic backend; authentication and project ownership.
- React workspace, dashboard, project management, catalogue and reports.
- Image upload, Konva region editing and optional automatic architectural detection.
- Local material simulation, optional local inpainting, local SAM masks and design history.
- Measurements, quantity and cost engine, estimates, PDF generation and persistence.
- Docker configuration, setup documentation, sample project and screenshot.

## Files

Implementation is in `backend/` and `frontend/`; setup and design notes are in `README.md` and `docs/`. Migrations are in `backend/migrations/`. Sample assets and screenshots are in `sample-data/` and `screenshots/`.

## Verification

Backend pytest: 16 passed. Frontend Vitest: 7 passed. Playwright: 2 passed. Production build: passed. Alembic upgrade and schema check: passed. Live external provider calls require credentials and were not run.

## Known limitations

Automatic detection supports optional Gemini/Groq free-tier vision or local OWLv2. Local SAM and inpainting require optional model dependencies and downloads. Provider outputs need review. Background jobs and rate limits are local to one API process. See `docs/limitations.md`.

## Next action

Configure provider credentials in `.env` to validate live detection and image editing with an authorized photograph.
