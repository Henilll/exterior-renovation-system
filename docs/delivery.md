# Delivery report

## Product

Facade Studio is the AI Exterior Renovation & Cost Estimation System. The working application includes accounts, project management, photo uploads, editable region outlines, material assignments, previews, measurements, cost estimates and PDF reports.

## Stack and architecture

React, TypeScript, Vite, Tailwind, shared shadcn style components, Lucide, React Router, TanStack Query, Zustand, React Hook Form, Zod, Konva, Axios and Recharts form the frontend. FastAPI, Pydantic, SQLAlchemy, Alembic, Pillow, OpenCV, NumPy and ReportLab form the backend. SQLite is the local database; PostgreSQL is supported through the optional driver.

The browser calls authenticated REST endpoints. The backend owns calculations, validates uploads and stores files outside the database. The schema relates users to projects, images, regions, assignments, measurements, design versions, estimates, report records, jobs and activity. See [architecture](architecture.md) and [API routes](api.md).

## AI integration

Configure `VISION_PROVIDER` and `VISION_API_KEY` for optional Gemini or Groq vision. Uploads then queue architectural detection and OpenCV refines suggested contours. Users review outlines and can request color suggestions in Design studio.

Material simulation works without credentials. Optional local models provide OWLv2 detection, SAM masks and Stable Diffusion inpainting. See [README](../README.md) for setup.

## Calculations

The backend converts dimensions to common units, subtracts openings, applies coverage, coats and wastage, then calculates material and labour costs and optional taxes. The PDF uses the same persisted estimate. See [calculations](calculations.md).

## Installation and URLs

Follow [README](../README.md) to install and run. The local frontend is http://localhost:5173, the API is http://localhost:8000 and Swagger is http://localhost:8000/docs. Docker runs the frontend on http://localhost:8080. See [deployment](deployment.md).

## Repository and limitations

The project repository is [ai-exterior-renovation-system](https://github.com/Henilll/ai-exterior-renovation-system). A [submission example](../submission-example/renovation-report.pdf) includes the original image, renovated preview and estimate. Live provider calls require credentials. Outlines, previews and measurements require review. Deployment limitations are listed in [limitations](limitations.md).

## Verification results

- Backend pytest: 8 passed, including calculation examples, workflow persistence, PDF text, authorization and automatic outline processing.
- Frontend Vitest: 7 passed.
- Playwright: 2 passed (desktop workflow and mobile navigation).
- TypeScript and Vite production build: passed.
- Alembic upgrade and schema check: passed.
- npm audit: 0 reported vulnerabilities after dependency updates.

Provider calls were not run against live credentials. The automatic detection test uses a provider stub and real OpenCV contour processing. Docker deployment was documented but not run in this environment.
