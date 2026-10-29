from django.test import SimpleTestCase
from django.urls import reverse


class HomePageTests(SimpleTestCase):
    def test_resume_pdf(self):
        response = self.client.get(reverse("core:resume-pdf"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_home_page_lists_projects(self):
        """Project cards render and link straight to their GitHub repositories."""
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jasper Link")
        self.assertContains(response, 'class="project-card hud hud--panel"')
        self.assertContains(response, 'href="https://github.com/orgenom/JasperLink"')
        self.assertContains(response, "View on GitHub")
        self.assertNotContains(response, "{% include")

    def test_home_page_shows_no_posts_placeholder(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "No posts published yet.")

    def test_static_stylesheet_is_served(self):
        response = self.client.get("/static/core/css/base.css")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/css", response["Content-Type"])
