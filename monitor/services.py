import logging
from django.utils import timezone
from .models import Keyword, ContentItem, Flag

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Scoring engine
# ---------------------------------------------------------------------------

def compute_score(keyword_name: str, title: str, body: str) -> float:
    """
    Deterministic keyword scoring rules:
      - Exact keyword match in title  → 100
      - Partial keyword match in title → 70
      - Keyword found only in body    →  40
      - No match                      →   0

    'Exact' means the keyword appears as a whole word (space/boundary delimited).
    'Partial' means the keyword string appears anywhere inside the title.
    """
    kw = keyword_name.lower().strip()
    title_lower = title.lower()
    body_lower = body.lower()

    # Exact word boundary match in title
    title_words = title_lower.split()
    if kw in title_words:
        return 100.0

    # Partial substring match in title
    if kw in title_lower:
        return 70.0

    # Keyword found in body only
    if kw in body_lower:
        return 40.0

    return 0.0


# ---------------------------------------------------------------------------
# Suppression check
# ---------------------------------------------------------------------------

def is_suppressed(flag: Flag) -> bool:
    """
    A flag is suppressed when:
      1. Its status is 'irrelevant', AND
      2. The content item has NOT been updated since the suppression was set.

    If content.last_updated has advanced past suppressed_at_content_version,
    the suppression is lifted — the content changed, so it deserves fresh eyes.
    """
    if flag.status != Flag.STATUS_IRRELEVANT:
        return False

    if flag.suppressed_at_content_version is None:
        # Safety fallback: irrelevant but no version recorded → treat as suppressed
        return True

    # Suppression lifts if content was updated after the flag was dismissed
    return flag.content_item.last_updated <= flag.suppressed_at_content_version


# ---------------------------------------------------------------------------
# Core scan logic
# ---------------------------------------------------------------------------

def scan_content_items(content_items=None) -> dict:
    """
    Scan content items against all active keywords.

    Args:
        content_items: Optional queryset/list. Defaults to all ContentItems.

    Returns a summary dict: { created, updated, skipped, errors }
    """
    keywords = Keyword.objects.all()
    if not keywords.exists():
        logger.warning("Scan triggered but no keywords found.")
        return {"created": 0, "updated": 0, "skipped": 0, "errors": 0}

    if content_items is None:
        content_items = ContentItem.objects.all()

    summary = {"created": 0, "updated": 0, "skipped": 0, "errors": 0}

    for item in content_items:
        for keyword in keywords:
            try:
                _process_pair(keyword, item, summary)
            except Exception as exc:
                logger.error(
                    "Error processing keyword=%s content=%s: %s",
                    keyword.id, item.id, exc
                )
                summary["errors"] += 1

    logger.info(
        "Scan complete — created=%d updated=%d skipped=%d errors=%d",
        summary["created"], summary["updated"],
        summary["skipped"], summary["errors"],
    )
    return summary


def _process_pair(keyword: Keyword, item: ContentItem, summary: dict):
    """
    Handle one keyword × content_item pair:
      - Score the pair
      - Skip if score is 0 (no match)
      - If a flag exists and is suppressed → check if content changed
      - Create or update the flag accordingly
    """
    score = compute_score(keyword.name, item.title, item.body)

    if score == 0:
        summary["skipped"] += 1
        return

    flag, created = Flag.objects.get_or_create(
        keyword=keyword,
        content_item=item,
        defaults={
            "score": score,
            "status": Flag.STATUS_PENDING,
        },
    )

    if created:
        summary["created"] += 1
        return

    # --- Flag already exists — apply suppression logic ---

    if flag.status == Flag.STATUS_IRRELEVANT:
        if is_suppressed(flag):
            # Content unchanged since dismissal → keep suppressed, do nothing
            summary["skipped"] += 1
            return
        else:
            # Content has changed since dismissal → resurface the flag
            logger.info(
                "Resurfacing flag id=%d (content updated after suppression)", flag.id
            )
            flag.status = Flag.STATUS_PENDING
            flag.score = score
            flag.suppressed_at_content_version = None
            flag.reviewed_at = None
            flag.save()
            summary["updated"] += 1
            return

    # Flag exists but is pending or relevant — just refresh the score
    if flag.score != score:
        flag.score = score
        flag.save(update_fields=["score"])
        summary["updated"] += 1
    else:
        summary["skipped"] += 1
