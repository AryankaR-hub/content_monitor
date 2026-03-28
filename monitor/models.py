from django.db import models


class Keyword(models.Model):
    name = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ContentItem(models.Model):
    SOURCE_CHOICES = [
        ("newsapi", "NewsAPI"),
        ("rss", "RSS"),
        ("mock", "Mock"),
    ]

    title = models.CharField(max_length=500)
    source = models.CharField(max_length=100, choices=SOURCE_CHOICES, default="mock")
    body = models.TextField()
    last_updated = models.DateTimeField()
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Prevent exact duplicate imports from the same source
        unique_together = ("title", "source")

    def __str__(self):
        return f"[{self.source}] {self.title}"


class Flag(models.Model):
    STATUS_PENDING = "pending"
    STATUS_RELEVANT = "relevant"
    STATUS_IRRELEVANT = "irrelevant"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_RELEVANT, "Relevant"),
        (STATUS_IRRELEVANT, "Irrelevant"),
    ]

    keyword = models.ForeignKey(
        Keyword, on_delete=models.CASCADE, related_name="flags"
    )
    content_item = models.ForeignKey(
        ContentItem, on_delete=models.CASCADE, related_name="flags"
    )
    score = models.FloatField()
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING
    )
    flagged_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    # Suppression tracking: we record the content's last_updated at the time
    # the flag was marked irrelevant. If content.last_updated advances past
    # this value, the suppression is lifted and the item can be re-flagged.
    suppressed_at_content_version = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("keyword", "content_item")

    def __str__(self):
        return f"Flag({self.keyword} × {self.content_item} → {self.status})"