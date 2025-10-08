from django.test import TestCase
from django.urls import reverse
from django.utils import timezone


class HomePageTests(TestCase):
    def test_home_page_contains_time_context(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Hello world!")
        # The view passes an aware datetime so Django can render it safely.
        self.assertIn("current_time", response.context)
        self.assertTrue(timezone.is_aware(response.context["current_time"]))

    def test_current_time_api(self):
        response = self.client.get(reverse("core:current-time"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("current_time", payload)
        self.assertIn("timezone", payload)

    def test_resume_pdf(self):
        response = self.client.get(reverse("core:resume-pdf"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))
