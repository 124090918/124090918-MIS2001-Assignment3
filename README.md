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
<http://localhost:8000/api/health>. Database files live in the ignored `db-data/`
folder, and `db/init/01-init.sql` creates and seeds the schema on the first start.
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
