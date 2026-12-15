from django.test import SimpleTestCase
from django.urls import reverse

from .content_helpers import TemporaryContent


class HomePageTests(SimpleTestCase):
    # region Orbit shell
    def test_home_page_is_a_terminal_session(self) -> None:
        """The hero is a whoami prompt with the name, the tagline if one is set, and contact links."""
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "$</span> whoami", html=False)
        self.assertContains(response, '<span class="visually-hidden">Christian Monegro</span>')
        self.assertContains(response, '<svg class="banner"')
        self.assertContains(response, 'href="https://github.com/orgenom"')
        self.assertContains(response, 'class="bd-earth"')
        self.assertContains(response, "core/js/backdrop.js")
        self.assertContains(response, "core/js/orbit.js")
        self.assertNotContains(response, "night-sky.js")

    def test_shell_loads_nothing_from_other_sites_and_has_a_loading_bar(self) -> None:
        """Fonts come from this site (preloaded), and every page has the loading bar and its script."""
        response = self.client.get(reverse("core:home"))
        self.assertNotContains(response, "fonts.googleapis.com")
        self.assertNotContains(response, "fonts.gstatic.com")
        self.assertContains(response, 'rel="preload" href="/static/core/fonts/inter-latin.woff2" as="font"')
        self.assertContains(response, 'class="loadbar" data-loadbar')
        self.assertContains(response, "core/js/loadbar.js")
        self.assertContains(response, "<noscript><style>.loadbar { display: none; }</style></noscript>")

    def test_shell_has_nav_and_status_bar(self) -> None:
        response = self.client.get(reverse("core:home"))
        self.assertNotContains(response, '>CM</a>')
        self.assertContains(response, f'href="{reverse("core:about")}"')
        self.assertContains(response, f'href="{reverse("core:resume-pdf")}"')
        self.assertContains(response, '<span class="status-bar__label">home</span>', html=True)
        self.assertContains(response, 'data-hotkey="h" aria-current="page">home</a>')
        about = self.client.get(reverse("core:about"))
        self.assertContains(about, 'href="/" data-hotkey="h">home</a>')

    def test_about_page_shows_existing_introduction(self) -> None:
        """About keeps the introduction and photo, and marks itself current in the nav."""
        response = self.client.get(reverse("core:about"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/about.html")
        self.assertContains(response, "<h1", count=1)
        self.assertContains(
            response,
            "Hey, Welcome to my personal website, where I share my projects and ideas. "
            "I have a passion for knowledge and challenges",
        )
        self.assertContains(response, "core/images/meanddad_crop.jpg")
        self.assertContains(response, 'aria-current="page">about</a>')
        self.assertContains(response, '<span class="status-bar__label">about</span>', html=True)
    # endregion

    # region Lists
    def test_home_page_lists_projects_as_rows(self) -> None:
        with TemporaryContent() as content:
            content.write(
                "projects", "demo.md",
                'title = "Demo"\nsummary = "A demo"\nyear = 2024\natlas = "demo"\nrepo_url = "https://github.com/x/demo"',
            )
            content.write("projects", "plain.md", 'title = "Plain"')
            response = self.client.get(reverse("core:home"))
        self.assertContains(response, '<span class="project-row__name">demo<span class="project-row__slash">/</span></span>', html=True)
        self.assertContains(response, "A demo")
        self.assertContains(response, '<span class="badge">atlas</span>', count=1, html=True)
        self.assertContains(response, 'href="/projects/demo/"')

    def test_home_page_shows_three_newest_posts(self) -> None:
        with TemporaryContent() as content:
            for day in range(1, 5):
                content.write("posts", f"p{day}.md", f'title = "Post {day}"\ndate = 2026-01-0{day}')
            response = self.client.get(reverse("core:home"))
        self.assertContains(response, "Post 4")
        self.assertContains(response, "Post 2")
        self.assertNotContains(response, "Post 1")

    def test_home_page_shows_empty_states(self):
        with TemporaryContent():
            response = self.client.get(reverse("core:home"))
        self.assertContains(response, "No posts published yet.")
        self.assertContains(response, "No projects published yet.")
    # endregion

    def test_resume_pdf(self):
        response = self.client.get(reverse("core:resume-pdf"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_static_assets_exist(self):
        """The shell's stylesheet and script are found by collectstatic."""
        from django.contrib.staticfiles import finders

        for path in ("core/css/base.css", "core/js/orbit.js"):
            self.assertIsNotNone(finders.find(path), path)
