# Run Facade Studio

This guide covers running Facade Studio on another computer. Choose Docker for a single command to start both services, or run the backend and frontend in separate terminals.

## Get the project

Install Git, then run these commands in a terminal.

```bash
git clone https://github.com/Henilll/ai-exterior-renovation-system.git
cd ai-exterior-renovation-system
```

Run the remaining commands from this folder unless a step says otherwise.

## Option 1 · Docker

Install Docker Desktop or Docker Engine with the Compose plugin. Start Docker, then run

```bash
docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080). The API documentation is at [http://localhost:8000/docs](http://localhost:8000/docs).

To run in the background and view logs

```bash
docker compose up --build -d
docker compose logs -f
```

Press Ctrl+C to leave the log view. To stop the services

```bash
docker compose down
```

The named volume keeps the database and images between restarts. To rebuild after pulling changes, run `docker compose up --build` again.

### Optional vision provider in Docker

Manual drawing and material previews work without a key. For cloud detection, copy `.env.example` to `.env` in the project folder and set the following values in your local file.

```dotenv
VISION_PROVIDER=gemini
VISION_API_KEY=your-key
VISION_MODEL=
```

Use `groq` for Groq. Create a key in [Google AI Studio](https://aistudio.google.com/apikey) or the [Groq Console](https://console.groq.com/keys). Free quotas and available models depend on the provider. Restart with `docker compose up --build` after changing the file. Keep the key in your local `.env` and out of Git.

## Option 2 · Run locally

Install Python 3.11 or 3.12, Node.js 22.13 or newer, and npm. Use two terminals for the running services.

### macOS or Linux

In terminal 1, from the project folder, create the environment and start the API. Use `python3.11` if that is your installed version.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp .env.example .env
python -m alembic -c backend/alembic.ini upgrade head
python -m uvicorn backend.app.main:app --reload --port 8000
```

In terminal 2, from the project folder, start the frontend.

```bash
cd frontend
npm ci
npm run dev
```

### Windows PowerShell

In terminal 1, from the project folder, run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

Use `py -3.11` if Python 3.11 is installed. In terminal 2, from the project folder, run

```powershell
cd frontend
npm ci
npm run dev
```

If PowerShell blocks the npm script, use `npm.cmd ci` and `npm.cmd run dev`.

### Open the app

Open [http://localhost:5173](http://localhost:5173). The API is at [http://localhost:8000](http://localhost:8000), with interactive documentation at [http://localhost:8000/docs](http://localhost:8000/docs).

The frontend proxies API requests to port 8000. Press Ctrl+C in each terminal to stop the services. On later starts, run the two server commands again. Activate the Python environment first on macOS or Linux.

For AI detection, add the vision settings shown above to your local `.env` and restart the API. The app can also use optional local models. See [local AI setup](README.md#fully-local-ai-models).

## First project

Open the demo workspace or sign in, create a project, upload a photo, confirm or draw regions, choose materials, review measurements and rates, then download the report. See the [user workflow](docs/workflow.md) for each step.

## Common issues

- If a port is already in use, stop the process using port 8000, 5173 or 8080 before starting the corresponding service.
- If Docker fails to start, check that Docker is running and inspect `docker compose logs`.
- If detection is unavailable, check the provider key and model settings, or draw polygons manually.
- If you already have a `.env` file, keep it when setting up again. Copying the example over it can erase your settings.
