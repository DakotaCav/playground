# playground — tiny to-do REST API

A minimal in-memory to-do API built with [FastAPI](https://fastapi.tiangolo.com/), with a pytest suite.

## Endpoints

| Method | Path | Description |
| ------ | ---- | ----------- |
| GET | `/health` | Health check |
| GET | `/todos` | List todos (optional `?done=true\|false` filter and `?q=` case-insensitive title search) |
| POST | `/todos` | Create a todo: `{"title": "...", "done": false}` |
| GET | `/todos/{id}` | Get one todo |
| PATCH | `/todos/{id}` | Update `title` and/or `done` |
| DELETE | `/todos/{id}` | Delete a todo |

Data lives in memory, so it resets when the server restarts.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run the app

```bash
uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs for interactive API docs, or try:

```bash
curl -X POST http://127.0.0.1:8000/todos -H "Content-Type: application/json" -d '{"title": "Buy milk"}'
curl http://127.0.0.1:8000/todos
```

## Run the tests

```bash
pytest
```

Add `-v` to see each test by name.
