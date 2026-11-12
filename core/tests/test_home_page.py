from django.test import SimpleTestCase
from django.urls import reverse


class HomePageTests(SimpleTestCase):
    # region About navigation
    def test_home_page_has_compact_about_link(self) -> None:
        """The hero links to About and the contact links without showing the biography."""
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, 'class="site-header hero" data-hero')
        self.assertContains(
            response,
            f'<a class="hero__more hud" href="{reverse("core:about")}" data-flip>',
        )
        self.assertContains(response, "More </span>About Me")
        self.assertContains(response, 'class="profile-links hud"', count=1)
        self.assertContains(response, "core/js/hero.js")
        self.assertNotContains(response, 'class="intro__greeting"')
        self.assertNotContains(
            response, "I have a passion for knowledge and challenges"
        )

    def test_about_page_shows_existing_introduction(self) -> None:
        """About preserves the current introduction, photo, and return link."""
        response = self.client.get(reverse("core:about"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/about.html")
        self.assertContains(response, "<h1", count=1)
        self.assertContains(response, "About Me")
        self.assertContains(
            response,
            "Hey, Welcome to my personal website, where I share my projects and ideas. "
            "I have a passion for knowledge and challenges",
        )
        self.assertContains(response, "core/images/meanddad_crop.jpg")
        self.assertContains(response, f'href="{reverse("core:home")}"')
        self.assertContains(response, "<span>Back</span>", html=True)

    # endregion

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

    def test_project_card_live_button_only_when_live_url_given(self) -> None:
        """A live_url adds a "View Live" button; cards without one keep only GitHub."""
        from django.template.loader import render_to_string

        base = {
            "heading": "Demo",
            "repo_url": "https://github.com/x/y",
            "tech_stack": "",
        }
        with_live = render_to_string(
            "core/components/project_list_item.html",
            {**base, "live_url": "https://demo.example"},
        )
        without_live = render_to_string("core/components/project_list_item.html", base)

        self.assertIn('href="https://demo.example"', with_live)
        self.assertIn("View Live", with_live)
        self.assertIn("project-card--live", with_live)
        self.assertNotIn("View Live", without_live)
        self.assertNotIn("project-card--live", without_live)

    def test_home_page_shows_no_posts_placeholder(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "No posts published yet.")

    def test_static_stylesheet_is_served(self):
        response = self.client.get("/static/core/css/base.css")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/css", response["Content-Type"])
