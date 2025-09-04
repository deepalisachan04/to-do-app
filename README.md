# TodoPro — Flask Todo App

A clean, ready-to-deploy Todo app with user auth, SQLite, filters, search, priority, due dates, and a small JSON API.

## Features
- Register / Login (hashed passwords via Werkzeug)
- Create, read, update, delete tasks
- Categories, priorities (Low/Medium/High), optional due date
- Search, filter (All/Active/Completed), sort (Newest, Due Date, Priority)
- Progress stats (total / active / done)
- JSON API for create/toggle/update/delete (auth required)
- Bootstrap 5 UI
- SQLite by default; switch to any SQL DB via `DATABASE_URL`

## Quick Start (Local)
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
# open http://localhost:5000
```

> First run will auto-create `todo.db`. Use the **Register** link to create your account.

## Environment Variables
- `SECRET_KEY` (recommended to set in production)
- `DATABASE_URL` e.g. `sqlite:///todo.db` (default), or Postgres/MySQL URI

## Deploy (Render/Railway/Heroku)
- Use this repo as a project
- Make sure `requirements.txt` and `Procfile` are present
- Set `PYTHON_VERSION` or include `runtime.txt` (Heroku-style) if needed
- Start command: `gunicorn app:app`

## Docker
```bash
docker build -t todopro .
docker run -p 8000:8000 -e SECRET_KEY=prod-secret todopro
# open http://localhost:8000
```

## API (Authenticated)
All endpoints require login (cookie session). Exempt from CSRF for convenience.

- `POST /api/todos` with JSON:
  ```json
  { "title": "Buy milk", "description": "2% fat", "category": "Home", "priority": "High", "due_date": "2025-09-15" }
  ```
- `POST /api/todos/<id>/toggle`
- `POST /api/todos/<id>` to update (partial JSON allowed)
- `DELETE /api/todos/<id>`

## Notes
- This is a minimal, production-friendly starter. For serious deployments, add HTTPS, secrets management, and DB migrations.
