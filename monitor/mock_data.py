"""
Mock content dataset used when no external API is configured.

Each entry mirrors what a real news/RSS API would return.
Chosen to exercise all scoring tiers:
  - Exact title matches   (score 100)
  - Partial title matches (score 70)
  - Body-only matches     (score 40)
  - No matches            (score 0, never flagged)
"""

MOCK_ARTICLES = [
    # --- Exact title matches (score 100) ---
    {
        "title": "Django Releases Security Update",
        "body": "The Django core team announced a patch for a critical vulnerability. "
                "All users on Django 4.x are advised to upgrade immediately.",
        "source": "mock",
        "last_updated": "2026-03-20T10:00:00Z",
    },
    {
        "title": "Python Tops Developer Survey for Fifth Year",
        "body": "Stack Overflow's annual survey confirms Python remains the most "
                "loved language among professional developers worldwide.",
        "source": "mock",
        "last_updated": "2026-03-21T08:30:00Z",
    },
    {
        "title": "Automation Cuts Manual Testing Time by 80 Percent",
        "body": "A case study from a mid-size fintech shows how test automation "
                "reduced QA cycles from two weeks to two days.",
        "source": "mock",
        "last_updated": "2026-03-22T14:00:00Z",
    },

    # --- Partial title matches (score 70) ---
    {
        "title": "Building a Django REST API from Scratch",
        "body": "Step by step guide to building production-ready APIs using "
                "Django REST Framework with authentication and pagination.",
        "source": "mock",
        "last_updated": "2026-03-19T09:00:00Z",
    },
    {
        "title": "Advanced Python Patterns for Clean Code",
        "body": "Explores decorators, context managers, and metaclasses "
                "to write more expressive and maintainable Python code.",
        "source": "mock",
        "last_updated": "2026-03-18T11:00:00Z",
    },
    {
        "title": "Modern Data Pipeline Architecture",
        "body": "How to design fault-tolerant data pipelines using Kafka, "
                "Airflow, and dbt for real-time analytics.",
        "source": "mock",
        "last_updated": "2026-03-17T16:00:00Z",
    },

    # --- Body-only matches (score 40) ---
    {
        "title": "Top Backend Frameworks in 2026",
        "body": "We compare FastAPI, Django, Flask, Rails, and Spring Boot "
                "across performance, ecosystem, and developer experience metrics.",
        "source": "mock",
        "last_updated": "2026-03-16T12:00:00Z",
    },
    {
        "title": "How Startups Are Scaling Engineering Teams",
        "body": "Interviews with CTOs reveal that python scripting and automation "
                "tooling are the first hires after product-market fit.",
        "source": "mock",
        "last_updated": "2026-03-15T10:30:00Z",
    },
    {
        "title": "CI/CD Best Practices for 2026",
        "body": "Modern delivery pipelines rely on a data pipeline mindset: "
                "every stage is observable, reproducible, and independently deployable.",
        "source": "mock",
        "last_updated": "2026-03-14T09:00:00Z",
    },

    # --- No keyword matches (score 0, never flagged) ---
    {
        "title": "Cooking Tips for Beginners",
        "body": "Best recipes for quick weeknight dinners with minimal ingredients.",
        "source": "mock",
        "last_updated": "2026-03-20T10:00:00Z",
    },
    {
        "title": "World Cup 2026 Preview",
        "body": "Group stage predictions, dark horse teams, and stadiums to watch.",
        "source": "mock",
        "last_updated": "2026-03-13T07:00:00Z",
    },
]


def get_mock_articles() -> list[dict]:
    """Return the mock article list. Easy to swap for a real API call later."""
    return MOCK_ARTICLES
