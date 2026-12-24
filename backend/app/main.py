from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="AI Exterior Renovation System",
    description="API for exterior renovation planning and cost estimation.",
    version="0.1.0",
)

# Frontend runs on the Vite dev server during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "AI Exterior Renovation System API"}


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
