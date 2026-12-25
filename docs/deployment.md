# Deployment notes

For local Docker deployment, run `docker compose up --build`. The frontend serves the SPA and proxies API requests to the backend. For production, terminate TLS at a reverse proxy, configure the exact frontend origin, disable demo mode and supply a strong JWT secret through the deployment secret manager. Set `APP_ENV=production` to enable secure cookies and require the secret.

Run `python -m alembic -c backend/alembic.ini upgrade head` before starting the API. Use a persistent image volume and PostgreSQL for shared deployments. Back up both the database and files. The in-process job runner and rate limiter are intended for a single instance; replace them with durable shared infrastructure before scaling. See [limitations](limitations.md).
