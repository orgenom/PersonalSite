from django.urls import path

from . import views

app_name = "comments"

urlpatterns = [
    path("<str:target_type>/<slug:slug>/", views.comments, name="thread"),
]
