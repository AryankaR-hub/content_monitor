from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APITestCase
from rest_framework import status

from .models import Keyword, ContentItem, Flag
from .services import compute_score, is_suppressed, scan_content_items


# ===========================================================================
# 1. Scoring logic tests
# ===========================================================================

class ScoringTests(TestCase):

    def test_exact_title_match_scores_100(self):
        score = compute_score("django", "Django Releases Update", "some body text")
        self.assertEqual(score, 100.0)

    def test_exact_match_is_case_insensitive(self):
        score = compute_score("django", "DJANGO Security Patch", "body")
        self.assertEqual(score, 100.0)

    def test_partial_title_match_scores_70(self):
        score = compute_score("django", "Building a Djangoproject Tutorial", "body")
        self.assertEqual(score, 70.0)

    def test_body_only_match_scores_40(self):
        score = compute_score("django", "Top Backend Frameworks", "We compare django and flask")
        self.assertEqual(score, 40.0)

    def test_no_match_scores_zero(self):
        score = compute_score("django", "Cooking Tips", "Best recipes for beginners")
        self.assertEqual(score, 0.0)

    def test_exact_beats_partial(self):
        # "python" appears as exact word — should be 100 not 70
        score = compute_score("python", "Python Tips for Beginners", "body")
        self.assertEqual(score, 100.0)

    def test_multiword_keyword_body_match(self):
        score = compute_score("data pipeline", "Unrelated Title", "We built a data pipeline system")
        self.assertEqual(score, 40.0)

    def test_multiword_keyword_title_partial(self):
        score = compute_score("data pipeline", "Modern Data Pipeline Architecture", "body")
        self.assertEqual(score, 70.0)




class SuppressionTests(TestCase):

    def setUp(self):
        self.keyword = Keyword.objects.create(name="django")
        self.content = ContentItem.objects.create(
            title="Django News",
            source="mock",
            body="Some body",
            last_updated=timezone.now() - timedelta(days=2),
        )

    def _make_flag(self, status, suppressed_at_version=None):
        return Flag.objects.create(
            keyword=self.keyword,
            content_item=self.content,
            score=100,
            status=status,
            suppressed_at_content_version=suppressed_at_version,
        )

    def test_pending_flag_is_not_suppressed(self):
        flag = self._make_flag(Flag.STATUS_PENDING)
        self.assertFalse(is_suppressed(flag))

    def test_relevant_flag_is_not_suppressed(self):
        flag = self._make_flag(Flag.STATUS_RELEVANT)
        self.assertFalse(is_suppressed(flag))

    def test_irrelevant_flag_with_unchanged_content_is_suppressed(self):
        # Suppressed at same timestamp as content → still suppressed
        flag = self._make_flag(
            Flag.STATUS_IRRELEVANT,
            suppressed_at_version=self.content.last_updated,
        )
        self.assertTrue(is_suppressed(flag))

    def test_irrelevant_flag_lifts_when_content_updated(self):
        old_time = timezone.now() - timedelta(days=5)
        flag = self._make_flag(
            Flag.STATUS_IRRELEVANT,
            suppressed_at_version=old_time,
        )
        # Content was updated AFTER suppression → suppression should lift
        self.content.last_updated = timezone.now() - timedelta(days=1)
        self.content.save()
        flag.refresh_from_db()
        self.assertFalse(is_suppressed(flag))

    def test_irrelevant_flag_with_no_version_stays_suppressed(self):
        # Safety fallback — no version recorded but marked irrelevant
        flag = self._make_flag(Flag.STATUS_IRRELEVANT, suppressed_at_version=None)
        self.assertTrue(is_suppressed(flag))




class ScanServiceTests(TestCase):

    def setUp(self):
        self.keyword = Keyword.objects.create(name="django")
        self.content = ContentItem.objects.create(
            title="Django Releases Update",
            source="mock",
            body="Django is a powerful framework",
            last_updated=timezone.now() - timedelta(days=1),
        )

    def test_scan_creates_flag_for_match(self):
        summary = scan_content_items()
        self.assertEqual(summary["created"], 1)
        self.assertEqual(Flag.objects.count(), 1)

    def test_scan_scores_exact_title_match_correctly(self):
        scan_content_items()
        flag = Flag.objects.first()
        self.assertEqual(flag.score, 100.0)
        self.assertEqual(flag.status, Flag.STATUS_PENDING)

    def test_scan_does_not_create_flag_for_no_match(self):
        ContentItem.objects.create(
            title="Cooking Tips",
            source="mock",
            body="Best recipes for beginners",
            last_updated=timezone.now(),
        )
        scan_content_items()
        # Only the django article should be flagged
        self.assertEqual(Flag.objects.count(), 1)

    def test_scan_skips_suppressed_flag(self):
        scan_content_items()
        flag = Flag.objects.first()

        # Reviewer marks it irrelevant — snapshot current content version
        flag.status = Flag.STATUS_IRRELEVANT
        flag.suppressed_at_content_version = self.content.last_updated
        flag.save()

        # Run scan again — flag should stay suppressed
        summary = scan_content_items()
        self.assertEqual(summary["skipped"], 1)
        flag.refresh_from_db()
        self.assertEqual(flag.status, Flag.STATUS_IRRELEVANT)

    def test_scan_resurfaces_flag_when_content_changes(self):
        scan_content_items()
        flag = Flag.objects.first()

        # Mark irrelevant at old content version
        old_time = timezone.now() - timedelta(days=5)
        flag.status = Flag.STATUS_IRRELEVANT
        flag.suppressed_at_content_version = old_time
        flag.save()

        # Content gets updated AFTER suppression
        self.content.last_updated = timezone.now()
        self.content.save()

        # Scan should resurface the flag
        summary = scan_content_items()
        self.assertEqual(summary["updated"], 1)
        flag.refresh_from_db()
        self.assertEqual(flag.status, Flag.STATUS_PENDING)
        self.assertIsNone(flag.suppressed_at_content_version)

    def test_scan_with_no_keywords_returns_zero(self):
        Keyword.objects.all().delete()
        summary = scan_content_items()
        self.assertEqual(summary["created"], 0)
        self.assertEqual(Flag.objects.count(), 0)

    def test_second_scan_does_not_duplicate_flags(self):
        scan_content_items()
        scan_content_items()
        # Should still be exactly 1 flag, not 2
        self.assertEqual(Flag.objects.count(), 1)




class KeywordAPITests(APITestCase):

    def test_create_keyword(self):
        url = reverse("keyword-create")
        response = self.client.post(url, {"name": "Python"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Verify normalization to lowercase
        self.assertEqual(response.data["keyword"]["name"], "python")

    def test_create_duplicate_keyword_fails(self):
        Keyword.objects.create(name="django")
        url = reverse("keyword-create")
        response = self.client.post(url, {"name": "django"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_keyword_empty_name_fails(self):
        url = reverse("keyword-create")
        response = self.client.post(url, {"name": ""}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_keywords(self):
        Keyword.objects.create(name="django")
        Keyword.objects.create(name="python")
        url = reverse("keyword-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)


class ScanAPITests(APITestCase):

    def test_scan_endpoint_returns_200(self):
        Keyword.objects.create(name="django")
        url = reverse("scan")
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_scan_response_has_expected_keys(self):
        Keyword.objects.create(name="django")
        url = reverse("scan")
        response = self.client.post(url)
        self.assertIn("import", response.data)
        self.assertIn("scan", response.data)
        self.assertIn("message", response.data)

    def test_scan_creates_flags_in_db(self):
        Keyword.objects.create(name="django")
        self.client.post(reverse("scan"))
        self.assertGreater(Flag.objects.count(), 0)


class FlagAPITests(APITestCase):

    def setUp(self):
        self.keyword = Keyword.objects.create(name="django")
        self.content = ContentItem.objects.create(
            title="Django Security Update",
            source="mock",
            body="Important security patch",
            last_updated=timezone.now() - timedelta(days=1),
        )
        self.flag = Flag.objects.create(
            keyword=self.keyword,
            content_item=self.content,
            score=100.0,
            status=Flag.STATUS_PENDING,
        )

    def test_list_flags(self):
        url = reverse("flag-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_filter_flags_by_status(self):
        url = reverse("flag-list") + "?status=pending"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_filter_flags_invalid_status(self):
        url = reverse("flag-list") + "?status=unknown"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filter_flags_by_score_min(self):
        url = reverse("flag-list") + "?score_min=70"
        response = self.client.get(url)
        self.assertEqual(response.data["count"], 1)

        url = reverse("flag-list") + "?score_min=101"
        response = self.client.get(url)
        self.assertEqual(response.data["count"], 0)

    def test_get_single_flag(self):
        url = reverse("flag-detail", args=[self.flag.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.flag.id)

    def test_get_nonexistent_flag_returns_404(self):
        url = reverse("flag-detail", args=[9999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_flag_to_relevant(self):
        url = reverse("flag-update", args=[self.flag.id])
        response = self.client.patch(url, {"status": "relevant"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.flag.refresh_from_db()
        self.assertEqual(self.flag.status, Flag.STATUS_RELEVANT)

    def test_update_flag_to_irrelevant_sets_suppression(self):
        url = reverse("flag-update", args=[self.flag.id])
        response = self.client.patch(url, {"status": "irrelevant"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.flag.refresh_from_db()
        self.assertEqual(self.flag.status, Flag.STATUS_IRRELEVANT)
        # Suppression version must be recorded
        self.assertIsNotNone(self.flag.suppressed_at_content_version)

    def test_update_flag_invalid_status_fails(self):
        url = reverse("flag-update", args=[self.flag.id])
        response = self.client.patch(url, {"status": "maybe"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_nonexistent_flag_returns_404(self):
        url = reverse("flag-update", args=[9999])
        response = self.client.patch(url, {"status": "relevant"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)