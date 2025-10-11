"""Tests for the weather page view."""

from django.test import TestCase
from django.urls import reverse


class WeatherPageTests(TestCase):
    """Test cases for the weather page."""

    def test_weather_page_accessible(self):
        """Test that the weather page is accessible at /weather/."""
        response = self.client.get(reverse("core:weather"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/weather.html")

    def test_weather_page_contains_required_elements(self):
        """Test that the weather page contains the necessary HTML elements."""
        response = self.client.get(reverse("core:weather"))
        self.assertEqual(response.status_code, 200)
        
        # Check for key elements
        self.assertContains(response, "Weather Map")
        self.assertContains(response, "location-status")
        self.assertContains(response, "weather-map")
        self.assertContains(response, "weather-info")

    def test_weather_page_includes_javascript(self):
        """Test that the weather page includes the weather.js script."""
        response = self.client.get(reverse("core:weather"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "weather.js")
        self.assertContains(response, "weather.css")
