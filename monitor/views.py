import logging
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import render

from .models import Keyword, ContentItem, Flag
from .serializers import (
    KeywordSerializer,
    ContentItemSerializer,
    FlagSerializer,
    FlagStatusUpdateSerializer,
)
from .services import scan_content_items
from .mock_data import get_mock_articles

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# POST /keywords/
# ---------------------------------------------------------------------------

@api_view(["POST"])
def create_keyword(request):
    """
    Create a new keyword to monitor.

    Body: { "name": "django" }
    """
    serializer = KeywordSerializer(data=request.data)
    if serializer.is_valid():
        keyword = serializer.save()
        return Response(
            {
                "message": f"Keyword '{keyword.name}' created successfully.",
                "keyword": KeywordSerializer(keyword).data,
            },
            status=status.HTTP_201_CREATED,
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
def list_keywords(request):
    """
    GET /keywords/ — list all tracked keywords.
    """
    keywords = Keyword.objects.all().order_by("name")
    serializer = KeywordSerializer(keywords, many=True)
    return Response({"count": keywords.count(), "keywords": serializer.data})


# ---------------------------------------------------------------------------
# POST /scan/
# ---------------------------------------------------------------------------

@api_view(["POST"])
def trigger_scan(request):
    """
    Ingest mock articles into ContentItem table, then run the
    keyword matching scan across all content.

    Returns a summary of flags created, updated, and skipped.
    """
    articles = get_mock_articles()
    imported_count = 0
    skipped_count = 0

    for article in articles:
        obj, created = ContentItem.objects.update_or_create(
            title=article["title"],
            source=article["source"],
            defaults={
                "body": article["body"],
                "last_updated": article["last_updated"],
            },
        )
        if created:
            imported_count += 1
        else:
            skipped_count += 1

    # Run the scan across all content items
    summary = scan_content_items()

    return Response(
        {
            "message": "Scan completed successfully.",
            "import": {
                "imported": imported_count,
                "already_existed": skipped_count,
            },
            "scan": summary,
        },
        status=status.HTTP_200_OK,
    )


# ---------------------------------------------------------------------------
# GET /flags/
# ---------------------------------------------------------------------------

@api_view(["GET"])
def list_flags(request):
    """
    List all flags with optional filtering.

    Query params:
      ?status=pending|relevant|irrelevant
      ?keyword=<id>
      ?score_min=<float>
    """
    flags = Flag.objects.select_related(
        "keyword", "content_item"
    ).order_by("-score", "-flagged_at")

    # --- Filters ---
    status_filter = request.query_params.get("status")
    if status_filter:
        valid = [Flag.STATUS_PENDING, Flag.STATUS_RELEVANT, Flag.STATUS_IRRELEVANT]
        if status_filter not in valid:
            return Response(
                {"error": f"Invalid status. Choose from: {', '.join(valid)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        flags = flags.filter(status=status_filter)

    keyword_filter = request.query_params.get("keyword")
    if keyword_filter:
        flags = flags.filter(keyword_id=keyword_filter)

    score_min = request.query_params.get("score_min")
    if score_min:
        try:
            flags = flags.filter(score__gte=float(score_min))
        except ValueError:
            return Response(
                {"error": "score_min must be a number."},
                status=status.HTTP_400_BAD_REQUEST,
            )

    serializer = FlagSerializer(flags, many=True)
    return Response(
        {
            "count": flags.count(),
            "filters_applied": {
                "status": status_filter,
                "keyword": keyword_filter,
                "score_min": score_min,
            },
            "flags": serializer.data,
        }
    )


# ---------------------------------------------------------------------------
# PATCH /flags/<id>/
# ---------------------------------------------------------------------------

@api_view(["PATCH"])
def update_flag_status(request, pk):
    """
    Update the review status of a flag.

    Body: { "status": "relevant" | "irrelevant" | "pending" }

    Suppression rule:
      Setting status to 'irrelevant' snapshots content's last_updated.
      The flag will not reappear on future scans unless the content changes.
    """
    try:
        flag = Flag.objects.select_related("content_item").get(pk=pk)
    except Flag.DoesNotExist:
        return Response(
            {"error": f"Flag with id={pk} does not exist."},
            status=status.HTTP_404_NOT_FOUND,
        )

    old_status = flag.status
    serializer = FlagStatusUpdateSerializer(flag, data=request.data, partial=True)

    if serializer.is_valid():
        updated_flag = serializer.save()
        new_status = updated_flag.status

        # Build a helpful message describing what happened
        if new_status == Flag.STATUS_IRRELEVANT:
            message = (
                f"Flag marked irrelevant. Suppressed until content "
                f"'{updated_flag.content_item.title}' is updated."
            )
        elif old_status == Flag.STATUS_IRRELEVANT and new_status != Flag.STATUS_IRRELEVANT:
            message = "Flag reopened. Suppression cleared."
        else:
            message = f"Flag status updated to '{new_status}'."

        return Response(
            {
                "message": message,
                "flag": FlagSerializer(updated_flag).data,
            }
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------------------------
# GET /flags/<id>/
# ---------------------------------------------------------------------------

@api_view(["GET"])
def get_flag(request, pk):
    """
    Retrieve a single flag by id.
    Useful for inspecting suppression state after review.
    """
    try:
        flag = Flag.objects.select_related("keyword", "content_item").get(pk=pk)
    except Flag.DoesNotExist:
        return Response(
            {"error": f"Flag with id={pk} does not exist."},
            status=status.HTTP_404_NOT_FOUND,
        )

    return Response(FlagSerializer(flag).data)

def home(request):
    return render(request, "monitor/index.html")