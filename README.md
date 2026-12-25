# Facade Studio

A full-stack workspace for exterior renovation planning. Upload a house photo, confirm building regions, assign finishes, compare previews, enter measurements and download a cost report.

![Workspace overview](screenshots/overview.png)

## Demo video

[![Watch the Facade Studio demo on YouTube](https://img.youtube.com/vi/54Wy1xoKQlE/hqdefault.jpg)](https://youtu.be/54Wy1xoKQlE)

[Watch the demo on YouTube](https://youtu.be/54Wy1xoKQlE)

## Submission example

The example includes the original photograph, the renovated preview and the exported cost report.

| Original photograph | Renovated preview |
| --- | --- |
| ![Original house](submission-example/original-house.png) | ![Renovated house](submission-example/renovated-preview.png) |

Download the [renovation report](submission-example/renovation-report.pdf) for the area estimates, quantities, material and labour costs, and assumptions. This example covers a glass door and a side wall. The grand total is INR 20,054.36, including INR 1,000 in additional charges. Rates and measurements are illustrative.

## Workflow screenshots

### 1. Material library

Browse finishes, customize rates or add a material to the library.

![Material library with customizable finishes](screenshots/material-library.png)

### 2. Building regions

Request AI suggestions for building parts or draw a polygon manually. Select parts to renovate and adjust their outlines before confirming them.

![Building regions with detected outlines and polygon tools](screenshots/building-regions.png)

### 3. Choose materials

Select a surface on the photograph, choose a finish and compare the live preview with the original.

![Material selection and live comparison](screenshots/material-selection.png)

### 4. Measurements

Calculate regions using a reference such as an assumed 3 × 7 ft door. Users can supply a known reference or adjust measurements. A single photo provides approximate scale.

![Automatic surface measurements](screenshots/measurements.png)

### 5. Estimation settings

Edit coverage, coats, wastage, material rates, labour rates and quantities for each region.

![Editable estimation inputs](screenshots/estimation-inputs.png)

### 6. Estimation summary

Review material and labour costs, additional charges and tax. Open the report to download the estimate with both images.

![Cost summary and grand total](screenshots/estimation-summary.png)

## System architecture

```mermaid
flowchart LR
  UI[React workspace] -->|API requests and uploads| API[FastAPI]
  API --> DB[(SQLAlchemy / SQLite or PostgreSQL)]
  API --> Store[Image storage]
  API --> Jobs[Background image jobs]
  Jobs --> Overlay[OpenCV simulation]
  Jobs --> Vision[Optional Gemini or Groq vision]
  Jobs --> Local[Optional local detection and inpainting]
  Jobs --> SAM[Optional local SAM]
  API --> Engine[Measurement and cost services]
  Engine --> DB
  API --> PDF[ReportLab PDF]
```

## User workflow

```mermaid
flowchart TD
  A[Open workspace or sign in] --> B[Create project and upload photo]
  B --> C[Detect building parts or draw polygons]
  C --> D[Adjust and confirm regions]
  D --> E[Choose or customize materials]
  E --> F[Compare original and renovation preview]
  E --> G[Calculate or adjust measurements]
  G --> H[Review quantities and edit rates]
  H --> I[Review cost breakdown]
  F --> J[Select preview for report]
  I --> K[Download PDF report]
  J --> K
```

## Run locally

Requirements: Python 3.11 or 3.12, Node.js 22.13 or newer, npm. No AI credentials are needed for manual editing and material simulation.

From the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
python -m alembic -c backend/alembic.ini upgrade head
python -m uvicorn backend.app.main:app --reload --port 8000
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). The API is at [http://localhost:8000](http://localhost:8000) and its interactive documentation is at [http://localhost:8000/docs](http://localhost:8000/docs).

Development opens a private guest workspace with an illustrative sample project. Use the account menu to register and retain that workspace, or sign in to an existing account. Data lives in `data/studio.db` and images in `data/images`. Set `DEMO_MODE=false` to require registration.

## Docker

```bash
docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080). The named volume stores the database and images. The provided Compose configuration is for local development.

## What is implemented

- Registration, login, logout, password hashing, JWT sessions and project ownership.
- Database backed dashboard, search, filtering, pagination, project editing, duplication and deletion.
- Validated image upload with original preservation and resized processing copies.
- Konva polygon drawing, editing, moving, undo and redo, zoom, pan and confirmation.
- Automatic architectural outlines for walls, doors, windows, balconies, pillars and railings using optional Gemini/Groq vision or local models. Manual editing works without either.
- Interactive photo previews with click-to-select surfaces, original/finish comparison, lighting-aware textures and custom texture uploads.
- Guided next/previous step navigation across the workspace. Skip Design studio to select the saved live material preview for the PDF, which includes the original and renovated images.
- Searchable catalogue of 44 finishes, including doors, window glazing, stone, tiles, railings, gates, panels and coatings. Custom materials and textures can be assigned per region.
- Local OpenCV material rendering, optional local generative inpainting, version history and comparison.
- Automatic area estimates from a confirmed door or a known reference rectangle, with opening subtraction and railing lengths. Manual measurements and planar calibration remain available.
- Backend quantity, labour, tax and cost calculations, editable assumptions and automatic estimate updates.
- ReportLab PDFs using the saved calculation result, with project images, measurements and cost breakdown.
- Alembic migrations, SQLite by default, PostgreSQL compatible models and Docker configuration.

## Free vision and local previews

Material previews, measurements, estimates and reports work without an API key. The app has no paid image API integration. Its default preview applies colors and procedural textures to the selected regions, preserving the rest of the photograph.

For automatic outlines and AI color suggestions, choose a free-tier vision provider. Create a key in [Google AI Studio](https://aistudio.google.com/apikey) or the [Groq Console](https://console.groq.com/keys). Put one of these configurations in the root `.env`, then restart the backend.

```dotenv
VISION_PROVIDER=gemini
VISION_API_KEY=your-key
VISION_MODEL=
```

Or use Groq.

```dotenv
VISION_PROVIDER=groq
VISION_API_KEY=your-key
VISION_MODEL=
```

The defaults are `gemini-3.5-flash-lite` and `qwen/qwen3.8-27b`. Model availability and free quotas depend on the account and region. Use a free-tier project without billing enabled if you want to avoid charges. The app sends the photo to the chosen provider for automatic outlines and when you request color suggestions. Review the provider's data terms before uploading private photos. Neither provider returns edited images in this integration. Apply suggested colors in Design studio, then generate a material simulation.

### Automatic measurements

Costs and missing measurements are calculated automatically when finishes are assigned. A confirmed door supplies an assumed 3 × 7 ft scale. Without a door, the app uses an assumed 4 × 4 ft window, a 30 × 12 ft wall, or a 30 × 20 ft image extent, in that order. Measurements are saved for the photograph automatically. In **Measurements**, use **Calculate all regions** to supply a known rectangle, or to recalculate using the door. Existing manual measurements are preserved unless replacement is selected. Length-priced finishes use the measured or estimated horizontal width. Wall openings are subtracted using the confirmed door, window and gate outlines. Areas assume a shared plane and are advisory. Perspective, hidden surfaces and actual door sizes can cause substantial errors. Verify dimensions before using the estimate.

### Fully local AI models

For automatic outlines without a cloud key, or local mask suggestions and generative image editing, install the optional dependencies.

```bash
source .venv/bin/activate
pip install -r backend/requirements-local-ai.txt
```

The first use downloads public model weights from Hugging Face. Local detection uses OWLv2 and mask suggestions use SAM. For generative previews, also set `LOCAL_INPAINT_ENABLED=true` in `.env` and restart the backend. The first local AI preview downloads the configured Stable Diffusion inpainting model. Downloads and inference can be large and slow, especially on CPU. Check the model licenses before use. The simulation remains available without these dependencies.

## Tests

```bash
python -m pytest backend/tests -q
cd frontend
npm test
npm run build
npm run e2e
```

Playwright starts isolated local servers on ports 8001 and 5174 and uses installed Google Chrome on macOS when present. Otherwise install its browser with `npx playwright install chromium`. The workflow uses a temporary database and image directory, separate from development data. Backend tests use a temporary database and storage. Live provider tests require credentials and are not part of the default suite.

## Deployment

For PostgreSQL, install `backend/requirements-postgres.txt` and set `DATABASE_URL=postgresql+psycopg://...`. Run Alembic before starting the API. Set `APP_ENV=production`, a strong `JWT_SECRET_KEY`, `DEMO_MODE=false`, and the exact HTTPS `FRONTEND_URL`. Serve the frontend and API behind the same HTTPS origin with `/api` proxied to FastAPI. Persist and back up the database and image directory. Production needs a shared rate limiter and durable job queue for multiple instances.

## Documentation

- [Architecture and schema](docs/architecture.md)
- [Workflow](docs/workflow.md)
- [API routes](docs/api.md)
- [Calculation methodology](docs/calculations.md)
- [Limitations](docs/limitations.md)
- [Delivery and verification](docs/delivery.md)

The sample photograph is sourced from [Unsplash](https://images.unsplash.com/photo-1600596542815-ffad4c1539a9). The sample measurements and INR rates are illustrative. AI previews and simulations are conceptual, not construction drawings.
