# TaskFlow — MIS2001 Individual Assignment 3

A small task manager built to demonstrate a three-tier application, containerization with
Docker, and CI/CD with GitHub Actions.

## Application structure (Step 1)

| Component | Technology | Location |
| --- | --- | --- |
| Frontend | Static HTML / CSS / JavaScript | `frontend/` |
| Backend | Python Flask REST API | `backend/` |
| Database | MySQL 8 | `db/init/01-init.sql` |

The frontend calls the backend through relative `/api` URLs. The backend exposes:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Liveness and database check |
| GET | `/api/tasks` | List all tasks |
| POST | `/api/tasks` | Create a task |
| GET | `/api/tasks/<id>` | Get one task |
| PUT / PATCH | `/api/tasks/<id>` | Update a task |
| DELETE | `/api/tasks/<id>` | Delete a task |
| GET | `/api/stats` | Task counts by status |

## Run the whole stack with Docker Compose (recommended)

Each component has its own image/container. nginx serves the frontend and proxies
`/api` to the Flask container, so no CORS setup is needed.

```bash
cp .env.example .env          # optional: change the development passwords
docker compose up --build -d
docker compose ps             # wait until all three services are healthy
```

Open <http://localhost:8000>. The API is reachable at
<http://localhost:8000/api/health>. Database files live in the Docker named volume
`db-data`, and `db/init/01-init.sql` creates and seeds the schema on the first start.
To change the host port, edit `FRONTEND_PORT` in `.env`.

Useful commands:

```bash
docker compose logs -f backend
docker compose down              # stop, keep the data
docker compose down -v           # stop and remove volumes/data
```

## Run locally without containers

1. Start a MySQL 8 server on `127.0.0.1:3306` and create a `taskflow` database, or use
   Docker Compose (see above).
2. Set the connection settings and start Flask, which also serves the frontend:

   ```bash
   export DB_HOST=127.0.0.1 DB_PORT=3306 DB_NAME=taskflow \
          DB_USER=taskflow DB_PASSWORD=taskflowpass
   pip install -r backend/requirements.txt
   SERVE_FRONTEND=1 python backend/app.py
   ```

3. Open <http://localhost:5000>.

## Run the tests

```bash
cd backend
python -m pytest -q
```

The tests inject an in-memory store, so no running database is required.

## CI/CD with GitHub Actions (Step 4)

`.github/workflows/ci-cd.yml` defines a three-stage pipeline:

1. **Integration** — on every pull request and push to `main`: install Python
   dependencies, run the API tests, and validate `docker-compose.yml`.
2. **Build and publish** — build the backend and frontend images with Docker Buildx
   and publish them to GitHub Container Registry (`ghcr.io`) on pushes to `main`.
   On pull requests the images are built but not pushed.
3. **Deploy and verify** — on successful pushes to `main`: start all three containers
   with Compose on the runner, wait for `/api/health`, check that the frontend loads,
   then tear the stack down. This is a repeatable deployment smoke test; no external
   server or secret is required.

The workflow can also be started manually from the **Actions** tab
(`workflow_dispatch`). `GITHUB_TOKEN` is used for GHCR login, so no extra secret
must be configured. If repository settings make packages read-only for the token,
enable **Settings → Actions → General → Workflow permissions → Read and write**.

## Repository setup for grading

1. Push `main` (Step 1) and the `feature/containerization` branch (Steps 3–4) to the
   GitHub repository.
2. Open a pull request from `feature/containerization` into `main`; this PR contains
   the Docker files and demonstrates the Step 3 changes.
3. Merge the PR. The merge triggers the workflow on `main`; check the **Actions** tab
   for a successful run.
4. Add `baozhuolan@cuhk.edu.cn` and `xiasijie@cuhk.edu.cn` as collaborators under
   **Settings → Collaborators and teams**.

## Final verification

The final merge into `main` passes the complete workflow: integration tests, image
build and publication to GHCR, and the "Deploy and verify" smoke test that starts
all three containers and checks `/api/health` plus the frontend page. Both the
course instructor and the TA have been added as repository collaborators.
