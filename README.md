# Calculations App

A FastAPI application for authenticated users to create, browse, read, edit, and delete calculations, including addition, subtraction, multiplication, division, and modulus operations. The dashboard also summarizes each user's calculation history with usage metrics. Users can manage their profile details and passwords.

## Requirements

- Python 3.11 or later
- Docker Compose (recommended), or PostgreSQL if running the app directly

## Run with Docker Compose

Docker Compose starts the application and PostgreSQL database:

```bash
docker compose up --build
```

Open [http://localhost:8000](http://localhost:8000). The database initializes the `fastapi_db` application database and `fastapi_test_db` test database on first startup.

Stop the services with `Ctrl+C`, or run `docker compose down` in another terminal. Database data is kept in a Docker volume.

## Run locally with Python

Start the PostgreSQL service from Docker Compose:

```bash
docker compose up -d db
```

Create and activate a virtual environment, then install dependencies:

```bash
python3.11 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, create and activate it with:

```powershell
py -3.11 -m venv venv
venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Start the application using the development database:

```bash
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fastapi_db
uvicorn app.main:app --reload
```

In PowerShell, set the database URL with `$env:DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/fastapi_db"` before running `uvicorn app.main:app --reload`.

The application is available at [http://localhost:8000](http://localhost:8000). Set `JWT_SECRET_KEY` and `JWT_REFRESH_SECRET_KEY` to private values in your environment for local use; do not use development secrets in production.

After signing in, use **Profile** in the navigation to update your username or email. The same page lets you change your password after verifying the current password; you will be signed out and must sign in again with the new password.

## Run tests locally

Use the dedicated test database. The test setup drops and recreates its tables, so do not point `DATABASE_URL` at a database containing data you need.

Install the Playwright Chromium browser. On Linux, install its system dependencies as well:

```bash
python -m playwright install --with-deps chromium
```

On macOS or Windows, use:

```bash
python -m playwright install chromium
```

Set the test database URL and run the test suites:

```bash
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fastapi_test_db
pytest tests/unit/
pytest tests/integration/
pytest tests/e2e/
```

In PowerShell, set `$env:DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/fastapi_test_db"` before running the pytest commands.

To run all tests in one command, use `pytest`.

## Docker Hub

Published images: [anutale/fa26-is601851_assignment14_bread](https://hub.docker.com/r/anutale/fa26-is601851_assignment14_bread)
