# StalAuk

Stalzone auction site and backend API.

Подробная спецификация: [SPEC.md](SPEC.md), [SPEC.docx](SPEC.docx).

## Backend

Minimal FastAPI application without a frontend.

### Run

```bash
pip install -r requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

Open http://127.0.0.1:8000/docs for Swagger UI.

### Registration

`POST /users/register`

```json
{
  "email": "user@example.com",
  "username": "user_1",
  "password": "password123"
}
```

Users are stored in `backend/app.db`. Passwords are hashed with bcrypt.
