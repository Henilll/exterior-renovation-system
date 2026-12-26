# Deploy RenovaScope with Vercel and Neon

Use two Vercel projects from this repository. The frontend proxies requests to the FastAPI project. Neon provides PostgreSQL for application records, images and shared rate counters. Accounts and sessions are managed by the application.

## 1. Create the Neon database

Create a project at [Neon](https://neon.com/). In **Connect**, copy the pooled connection string for the application. Use a direct connection for migrations. Keep `sslmode=require` in the URL. See the [Neon connection guide](https://neon.com/docs/connect/connection-pooling).

## 2. Prepare the database

From the repository root, install Python 3.12 dependencies in a virtual environment.

```bash
python -m pip install -r requirements.txt
```

Set the following variables in a local `.env` or your shell. Replace the examples with your values. Generate a secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

```dotenv
APP_ENV=production
DEMO_MODE=false
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DATABASE?sslmode=require
JWT_SECRET_KEY=your-long-random-secret
```

Run migrations using the direct Neon connection, then seed the catalogue.

```bash
python -m alembic -c backend/alembic.ini upgrade head
python -m scripts.seed_catalogue
```

The migration creates tables for media and shared rate counters. Images are stored in PostgreSQL and count toward your Neon storage quota. For large photo collections, consider moving media to object storage.

## 3. Deploy the API

1. Import the repository into Vercel.
2. Set the root directory to the repository root and select the **FastAPI** preset.
3. Add `APP_ENV=production`, `DEMO_MODE=false`, `JWT_SECRET_KEY` and the pooled Neon `DATABASE_URL` in project settings.
4. Set `FRONTEND_URL` to the exact HTTPS frontend origin after deploying the frontend.
5. Deploy and note the API URL. The health endpoint is `/api/health`.

The root entry point is `main.py`. Vercel installs the root `requirements.txt`.

## 4. Deploy the frontend

1. Import the same repository into a second Vercel project.
2. Set the root directory to `frontend` and select the **Vite** preset.
3. Set `BACKEND_URL` to the API origin, for example `https://your-api.vercel.app`.
4. Deploy the frontend. Set the API project’s `FRONTEND_URL` to the frontend origin and redeploy the API.
5. Open the frontend, create an account and upload a photo.

The frontend proxy keeps session cookies on the frontend origin. Use separate Neon branches and secrets for preview environments when needed.

## Public assignment workspace

On Vercel, public workspace access is enabled by default. Visitors receive a private guest session automatically and can create projects without signing up. Set `PUBLIC_WORKSPACE=false` in the API project if you want to restore account based access.

Guest access is tied to the browser session cookie, which expires after seven days. Clearing cookies or switching browsers loses access to that guest's projects.

## 5. Optional AI detection

Set these variables in the API project and redeploy.

```dotenv
VISION_PROVIDER=gemini
VISION_API_KEY=your-key
VISION_MODEL=
```

Use `groq` for Groq. Manual polygons and material simulation work without a key. Local model weights and GPU inference are outside this Vercel setup.

## Runtime limits

The upload limit defaults to 3 MB on Vercel. Resize larger photos before uploading. Image jobs run within the API request and must finish within the function duration limit. Long running jobs need a separate worker service. Temporary files are cached on the function filesystem and persisted in Neon.

Rate counters are shared through PostgreSQL. Periodically remove old entries from `rate_limits` as traffic grows. Vercel and Neon plan limits apply.

## Troubleshooting

- For database errors, check the connection string and migration status.
- For a 403 on writes, check that `FRONTEND_URL` matches the frontend origin.
- For a 413, resize the photo to fit the upload limit.
- For missing materials, run the catalogue seed command against the target database.

See [Vercel FastAPI deployment](https://vercel.com/docs/frameworks/backend/fastapi) for platform details.
