from datetime import date

from django.test import TestCase
from django.urls import reverse
from core.models import Blog, BlogListItem, Project, ProjectListItem


class HomePageTests(TestCase):
    def test_resume_pdf(self):
        response = self.client.get(reverse("core:resume-pdf"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_project_tech_stack_parsing(self):
        project = Project(
            title="Parser Test",
            slug="parser-test",
            summary="Testing parser",
            description={"Overview": "Ensures helper trims data."},
            tech_stack="Django,  Celery ,",
        )
        self.assertEqual(project.tech_stack_items(), ["Django", "Celery"])
        self.assertEqual(
            project.description_sections(),
            [("Overview", "Ensures helper trims data.")],
        )
        self.assertEqual(
            project.modal_template_candidates,
            [
                "core/projects/parser-test.html",
                "core/projects/default_modal.html",
            ],
        )

    def test_home_page_includes_project_and_blog_components(self):
        project = Project.objects.create(
            title="Personal Site",
            slug="personal-site",
            summary="A lean Django starter.",
            description={"Overview": "Longer description of the personal site project."},
            repo_url="https://github.com/example/personal-site",
            live_url="https://example.com",
            tech_stack="Django, HTMX",
        )
        ProjectListItem.objects.create(
            project=project,
            heading="Personal Site",
            blurb="Django-powered personal website.",
            display_order=1,
        )
        blog = Blog.objects.create(
            title="Building Components in Django",
            slug="building-components",
            summary="Break down UI into reusable templates.",
            description={"Summary": "Use template partials and include tags to share markup."},
            published_at=date.today(),
            external_url="https://example.com/blog/components",
        )
        BlogListItem.objects.create(
            blog=blog,
            heading="Component Patterns",
            teaser="Understand how to build component-driven pages.",
            display_order=1,
        )

        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("project_list_items", response.context)
        self.assertIn("blog_list_items", response.context)
        self.assertContains(response, "Personal Site")
        self.assertContains(response, "Component Patterns")

    def test_blog_modal_template_candidates(self):
        blog = Blog(
            title="Custom Modal",
            slug="custom-modal",
            summary="Summaries remain optional.",
            description={"Body": "Long form content can live in templates."},
            published_at=date.today(),
        )
        self.assertEqual(
            blog.description_sections(),
            [("Body", "Long form content can live in templates.")],
        )
        self.assertEqual(
            blog.modal_template_candidates,
            [
                "core/blogs/custom-modal.html",
                "core/blogs/default_modal.html",
            ],
        )
