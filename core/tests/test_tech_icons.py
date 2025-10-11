"""Tests for tech icon template tags."""

from django.test import TestCase
from django.template import Context, Template
from django.urls import reverse


class TechIconTemplateTagsTests(TestCase):
    """Test the tech_icons template tag library."""

    def test_tech_icon_name_filter(self):
        """Test that tech names are normalized to icon identifiers."""
        template = Template("{% load tech_icons %}{{ tech|tech_icon_name }}")
        
        # Test basic normalization
        self.assertEqual(
            template.render(Context({"tech": "Python"})),
            "python"
        )
        
        # Test with spaces and special chars
        self.assertEqual(
            template.render(Context({"tech": "Next.js"})),
            "nextdotjs"
        )
        
        # Test case insensitivity
        self.assertEqual(
            template.render(Context({"tech": "DJANGO"})),
            "django"
        )

    def test_tech_icon_svg_url_filter(self):
        """Test that local static URLs are generated for existing files."""
        template = Template("{% load tech_icons %}{{ tech|tech_icon_svg_url }}")
        
        result = template.render(Context({"tech": "Python"}))
        self.assertEqual(result, "/static/core/svg/python.svg")
        
        result = template.render(Context({"tech": "Railway"}))
        self.assertEqual(result, "/static/core/svg/railway.svg")
        
        # Test CDN fallback for non-existent file
        result = template.render(Context({"tech": "NonExistentTech"}))
        self.assertEqual(result, "https://cdn.simpleicons.org/nonexistenttech")

    def test_tech_icon_img_filter(self):
        """Test that img tags are generated with proper attributes."""
        template = Template('{% load tech_icons %}{{ tech|tech_icon_img:"my-class" }}')
        
        result = template.render(Context({"tech": "Django"}))
        self.assertIn('src="/static/core/svg/django.svg"', result)
        self.assertIn('alt="Django"', result)
        self.assertIn('class="my-class"', result)
        self.assertIn('<img', result)

    def test_tech_stack_icons_tag(self):
        """Test that comma-separated tech stacks are converted to icons."""
        template = Template('{% load tech_icons %}{% tech_stack_icons "Python,Django,Railway" css_class="tech" %}')
        
        result = template.render(Context({}))
        self.assertIn("python", result)
        self.assertIn("django", result)
        self.assertIn("railway", result)
        self.assertEqual(result.count('<img'), 3)
        self.assertEqual(result.count('class="tech"'), 3)

    def test_tech_stack_icons_with_spaces(self):
        """Test that tech stack handles extra spaces."""
        template = Template('{% load tech_icons %}{% tech_stack_icons "Python,  Django ,Railway" %}')
        
        result = template.render(Context({}))
        # Should still produce 3 icons despite spacing
        self.assertEqual(result.count('<img'), 3)

    def test_tech_stack_icons_empty_string(self):
        """Test that empty strings are handled gracefully."""
        template = Template('{% load tech_icons %}{% tech_stack_icons "" %}')
        
        result = template.render(Context({}))
        self.assertEqual(result.strip(), "")

    def test_tech_stack_icons_url_mode(self):
        """Test generating URLs instead of img tags."""
        template = Template('{% load tech_icons %}{% tech_stack_icons "Python,Django" tag="url" %}')
        
        result = template.render(Context({}))
        self.assertIn("/static/core/svg/python.svg", result)
        self.assertIn("/static/core/svg/django.svg", result)
        self.assertNotIn("<img", result)

    def test_tech_stack_icons_name_mode(self):
        """Test generating icon names only."""
        template = Template('{% load tech_icons %}{% tech_stack_icons "Python,Django" tag="name" %}')
        
        result = template.render(Context({}))
        self.assertIn("python", result)
        self.assertIn("django", result)
        self.assertNotIn("<img", result)
        self.assertNotIn("http", result)

    def test_tech_icon_inclusion_tag(self):
        """Test the inclusion tag renders properly."""
        template = Template('{% load tech_icons %}{% tech_icon "Python" "custom-class" %}')
        
        result = template.render(Context({}))
        self.assertIn('src="/static/core/svg/python.svg"', result)
        self.assertIn('alt="Python"', result)
        self.assertIn('class="custom-class"', result)

    def test_split_filter(self):
        """Test the split filter for comma-separated strings."""
        template = Template('{% load tech_icons %}{% for tech in "Python,Django,Railway"|split:"," %}{{ tech }},{% endfor %}')
        
        result = template.render(Context({}))
        self.assertIn("Python", result)
        self.assertIn("Django", result)
        self.assertIn("Railway", result)

    def test_tech_icon_cdn_fallback(self):
        """Test that CDN is used as fallback when local file doesn't exist."""
        template = Template('{% load tech_icons %}{{ tech|tech_icon_svg_url }}')
        
        # Test a tech that doesn't have a local SVG file
        result = template.render(Context({"tech": "NonExistentTech"}))
        
        # Should fall back to CDN
        self.assertIn("https://cdn.simpleicons.org/", result)
        self.assertIn("nonexistenttech", result)


class TechIconsDemoViewTests(TestCase):
    """Test the tech icons demo view."""

    def test_tech_icons_demo_page_loads(self):
        """Test that the tech icons demo page is accessible."""
        response = self.client.get(reverse("core:tech-icons-demo"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/tech_icons_demo.html")

    def test_tech_icons_demo_contains_examples(self):
        """Test that the demo page contains example content."""
        response = self.client.get(reverse("core:tech-icons-demo"))
        self.assertContains(response, "Tech Icons - Custom Paths Demo")
        self.assertContains(response, "Python")
        self.assertContains(response, "Django")

