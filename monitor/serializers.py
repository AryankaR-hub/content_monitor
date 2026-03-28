from rest_framework import serializers
from .models import Keyword, ContentItem, Flag


class KeywordSerializer(serializers.ModelSerializer):
    class Meta:
        model = Keyword
        fields = ["id", "name", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_name(self, value):
        # Normalize to lowercase so "Python" and "python" don't duplicate
        return value.strip().lower()


class ContentItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentItem
        fields = ["id", "title", "source", "body", "last_updated", "imported_at"]
        read_only_fields = ["id", "imported_at"]


class FlagSerializer(serializers.ModelSerializer):
    # Nested read-only detail so API consumers get full context in one call
    keyword_name = serializers.CharField(source="keyword.name", read_only=True)
    content_title = serializers.CharField(source="content_item.title", read_only=True)
    content_source = serializers.CharField(source="content_item.source", read_only=True)
    content_last_updated = serializers.DateTimeField(
        source="content_item.last_updated", read_only=True
    )

    class Meta:
        model = Flag
        fields = [
            "id",
            "keyword",
            "keyword_name",
            "content_item",
            "content_title",
            "content_source",
            "content_last_updated",
            "score",
            "status",
            "flagged_at",
            "reviewed_at",
            "suppressed_at_content_version",
        ]
        read_only_fields = [
            "id",
            "keyword",
            "keyword_name",
            "content_item",
            "content_title",
            "content_source",
            "content_last_updated",
            "score",
            "flagged_at",
            "suppressed_at_content_version",
        ]


class FlagStatusUpdateSerializer(serializers.ModelSerializer):
    """
    Slim serializer used only for PATCH /flags/{id}/.
    Reviewers may only touch `status` — nothing else.
    """

    class Meta:
        model = Flag
        fields = ["id", "status"]
        read_only_fields = ["id"]

    def validate_status(self, value):
        allowed = [Flag.STATUS_PENDING, Flag.STATUS_RELEVANT, Flag.STATUS_IRRELEVANT]
        if value not in allowed:
            raise serializers.ValidationError(
                f"Status must be one of: {', '.join(allowed)}"
            )
        return value

    def update(self, instance, validated_data):
        from django.utils import timezone

        new_status = validated_data.get("status", instance.status)
        instance.status = new_status
        instance.reviewed_at = timezone.now()

        # When a reviewer marks a flag irrelevant, snapshot the content's
        # current last_updated. This is the suppression lock timestamp.
        # If content later changes (last_updated advances), this lock breaks.
        if new_status == Flag.STATUS_IRRELEVANT:
            instance.suppressed_at_content_version = (
                instance.content_item.last_updated
            )
        else:
            # Reviewer re-opened or marked relevant — clear suppression lock
            instance.suppressed_at_content_version = None

        instance.save()
        return instance
