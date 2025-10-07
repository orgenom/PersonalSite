from __future__ import annotations

from typing import Any

from django.http import HttpRequest, JsonResponse
from django.utils import timezone
from django.views.generic import TemplateView


class HomePageView(TemplateView):
    """Render the landing page with a friendly greeting."""

    template_name = "core/home.html"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        context["greeting"] = "Hello world!"
        context["current_time"] = now
        context["time_of_day"] = self._label_for_time_of_day(now)
        return context

    def _label_for_time_of_day(self, current_time: timezone.datetime) -> str:
        hour = current_time.hour
        if hour < 12:
            return "morning"
        if hour < 17:
            return "afternoon"
        return "evening"


def current_time_api(request: HttpRequest) -> JsonResponse:
    """Provide the current server time in ISO 8601 format."""

    now = timezone.now()
    return JsonResponse(
        {
            "current_time": now.isoformat(),
            "timezone": timezone.get_default_timezone_name(),
        }
    )

