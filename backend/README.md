# Bookly backend (FastAPI + PostgreSQL)

## Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows   (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # Linux/macOS: cp .env.example .env
# edit .env: DATABASE_URL and JWT_SECRET_KEY are required
alembic upgrade head
uvicorn app.main:app --reload
```

The `.env` file is read from `backend/` (a `.env` in the current directory is
also accepted). API docs: http://127.0.0.1:8000/docs

## Tests

```bash
pytest
```

## Notes

* **Weekdays** are stored as `0 = Saturday ... 6 = Friday` (same as the
  frontend). `app.modules.bookings.availability.to_app_weekday()` converts a date.
* **Working hours**: `PUT /api/business/branches/{id}/working-hours` replaces all
  hours of a branch atomically (several intervals per day allowed, e.g. a lunch
  break). `POST` adds one interval and returns 409 if it overlaps.
* **Assignments** (`/api/business/services/{id}/employees`,
  `/employees/{id}/branches`, `/branches/{id}/services`): an empty list means
  "no restriction".
* **Unpaid bookings** release their slot automatically after
  `PENDING_BOOKING_TTL_MINUTES` (checked lazily on availability / booking lists,
  no scheduler needed).
* **Rate limiting** on login/register is in-memory and per process. With several
  workers use a shared store (Redis) and run uvicorn with `--proxy-headers`
  behind a reverse proxy.
