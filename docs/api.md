# API

Open `/docs` on the backend for the live OpenAPI reference. Session cookies are HTTP only and same site strict. Bearer JWTs are also accepted by protected routes.

| Resource | Routes |
|---|---|
| Auth | POST /api/auth/register, /login, /logout, /guest; GET /api/auth/me |
| Projects | GET, POST /api/projects; GET, PATCH, DELETE /api/projects/{id}; POST /api/projects/{id}/duplicate |
| Images | POST /api/projects/{id}/images; GET /api/projects/{id}/media/{name} |
| Regions | POST /api/projects/{id}/regions; PATCH, DELETE /api/projects/{id}/regions/{region} |
| Assignments | PUT, DELETE /api/projects/{id}/regions/{region}/assignment |
| Materials | GET, POST /api/materials; PATCH, DELETE /api/materials/{id}; POST /api/materials/{id}/texture |
| Measurements | PUT /api/projects/{id}/measurements; read through project detail |
| Design | POST /api/projects/{id}/jobs, /segmentation; GET /api/projects/{id}/jobs/{job}; POST /api/projects/{id}/designs/{design}/select |
| Estimate | POST, GET /api/projects/{id}/estimation |
| Report | GET /api/projects/{id}/report |

## Automatic architectural outlines

- POST /api/projects/{id}/detection with an image ID queues detection on an existing photo.
- GET /api/projects/{id}/detection?image_id=... returns the latest job and proposals.
- POST /api/projects/{id}/detection/{job}/confirm or /dismiss with `{"indices":[0,1]}` reviews proposals.
- Configured uploads queue detection automatically. Poll the job endpoint for progress.
- GET /api/activity returns recent project activity for the current user.

- POST /api/projects/{id}/palette requests suggested region colors from the configured vision provider. Applying colors is a separate user action.
