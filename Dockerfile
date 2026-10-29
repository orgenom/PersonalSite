# syntax=docker/dockerfile:1

FROM python:3.14-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DJANGO_DEBUG=1 \
    DJANGO_SECRET_KEY=django-insecure-change-me \
    DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0

WORKDIR /app

# Install system dependencies for building Python packages
RUN apt-get update \
    && apt-get install --no-install-recommends -y build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

# Collect static files into STATIC_ROOT
RUN python manage.py collectstatic --noinput

EXPOSE 9000

CMD ["gunicorn", "personal_site.wsgi:application", "--bind", "0.0.0.0:9000"]

