# Content Monitor

A keyword-based content flagging and review system built with Django and Django REST Framework.

The system ingests content items, scores them against a list of monitored keywords, creates flags for matches, and supports a human review workflow with suppression rules.

---

## Tech Stack

- Python 3.12
- Django 6.0
- Django REST Framework
- SQLite (local development)

---

## Setup

**1. Clone the repository**
```bash
git clone <repo-url>
cd content_monitor
```

**2. Create and activate a virtual environment**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

**3. Install dependencies**
```bash
pip install django djangorestframework
```

**4. Apply migrations**
```bash
python manage.py migrate
```

**5. Create an admin user**
```bash
python manage.py createsuperuser
```

**6. Run the development server**
```bash
python manage.py runserver
```

The app is now running at:
- Homepage: http://127.0.0.1:8000/
- Admin panel: http://127.0.0.1:8000/admin/
- API base: http://127.0.0.1:8000/api/

---

## Content Source

This project uses a **local mock dataset** defined in `monitor/mock_data.py`.

The dataset contains 11 articles deliberately spread across all scoring tiers:
- 3 articles with exact keyword matches in title (score 100)
- 3 articles with partial keyword matches in title (score 70)
- 3 articles with keyword matches in body only (score 40)
- 2 articles with no keyword matches (never flagged)

This choice was made to keep the project self-contained and fully runnable without API keys. The `get_mock_articles()` function in `mock_data.py` can be swapped for a real API call (NewsAPI, RSS, etc.) without touching any other code.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/keywords/` | List all tracked keywords |
| POST | `/api/keywords/create/` | Add a new keyword |
| POST | `/api/scan/` | Import content and run matching scan |
| GET | `/api/flags/` | List all flags (filterable) |
| GET | `/api/flags/<id>/` | Get a single flag |
| PATCH | `/api/flags/<id>/update/` | Update flag review status |

### Flag filters
```
GET /api/flags/?status=pending
GET /api/flags/?status=relevant
GET /api/flags/?status=irrelevant
GET /api/flags/?keyword=1
GET /api/flags/?score_min=70
```

---

## Scoring Rules

| Score | Rule |
|-------|------|
| 100 | Exact keyword match as a whole word in title |
| 70 | Partial keyword substring match in title |
| 40 | Keyword found only in body |
| 0 | No match — flag is not created |

---

## Suppression Rule

This is the core business rule of the system.

When a reviewer marks a flag as **irrelevant**, the system snapshots `content_item.last_updated` into `flag.suppressed_at_content_version`. On all future scans:

- If `content.last_updated <= suppressed_at_content_version` → flag stays suppressed, scan skips it silently.
- If `content.last_updated > suppressed_at_content_version` → content has changed since dismissal, suppression is lifted, flag is reset to `pending` and resurfaces for review.

This means a reviewer's decision is always respected unless the underlying content actually changes.

---

## Sample curl Commands

**Add keywords**
```bash
curl -X POST http://127.0.0.1:8000/api/keywords/create/ \
     -H "Content-Type: application/json" \
     -d '{"name": "django"}'

curl -X POST http://127.0.0.1:8000/api/keywords/create/ \
     -H "Content-Type: application/json" \
     -d '{"name": "python"}'

curl -X POST http://127.0.0.1:8000/api/keywords/create/ \
     -H "Content-Type: application/json" \
     -d '{"name": "automation"}'

curl -X POST http://127.0.0.1:8000/api/keywords/create/ \
     -H "Content-Type: application/json" \
     -d '{"name": "data pipeline"}'
```

**Run a scan**
```bash
curl -X POST http://127.0.0.1:8000/api/scan/
```

**List all pending flags**
```bash
curl http://127.0.0.1:8000/api/flags/?status=pending
```

**Mark a flag irrelevant (triggers suppression)**
```bash
curl -X PATCH http://127.0.0.1:8000/api/flags/1/update/ \
     -H "Content-Type: application/json" \
     -d '{"status": "irrelevant"}'
```

**Mark a flag relevant**
```bash
curl -X PATCH http://127.0.0.1:8000/api/flags/1/update/ \
     -H "Content-Type: application/json" \
     -d '{"status": "relevant"}'
```

**Filter high-confidence flags only**
```bash
curl http://127.0.0.1:8000/api/flags/?score_min=70
```

---

## Running Tests
```bash
python manage.py test monitor --verbosity=2
```

37 tests covering:
- Scoring engine (all tiers, case insensitivity, multi-word keywords)
- Suppression logic (locked, lifted, no-version fallback)
- Scan service (flag creation, deduplication, resurfacing)
- All API endpoints (status codes, filters, validation, 404s)

---

## Assumptions and Trade-offs

**Mock data over live API** — Keeps the project fully runnable without credentials. The ingestion layer is isolated in `mock_data.py` so swapping to NewsAPI or an RSS feed requires changing one function.

**SQLite** — Sufficient for this scope. The ORM queries are standard and would work identically on PostgreSQL in production.

**No authentication** — The API is open for simplicity. In production, DRF's token or session authentication would be added to protect the review endpoints.

**Keyword normalization** — Keywords are lowercased and stripped on save. This prevents `"Django"` and `"django"` from being treated as different keywords.

**One flag per keyword-content pair** — Enforced via `unique_together`. Re-scans update the existing flag rather than creating duplicates. This keeps the flag table clean and makes suppression logic straightforward.

**Suppression via timestamp snapshot** — Chosen over a boolean flag because it carries semantic meaning: you can see exactly which version of the content was reviewed and whether it has since changed.
```


