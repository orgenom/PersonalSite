"""Template tags for rendering technology icons."""

from __future__ import annotations

from django import template
from django.templatetags.static import static
from django.utils.safestring import mark_safe

register = template.Library()


#region Icon mapping
# Map technology names to their icon identifiers
# You can use simple-icons.org slugs or custom SVG filenames
TECH_ICON_MAP = {
    # Programming Languages
    "python": "python",
    "javascript": "javascript",
    "typescript": "typescript",
    "java": "openjdk",
    "go": "go",
    "rust": "rust",
    "php": "php",
    "ruby": "ruby",
    "c": "c",
    "c++": "cplusplus",
    "c#": "dotnet",
    
    
    # Web Frameworks
    "django": "django",
    "flask": "flask",
    "fastapi": "fastapi",
    "react": "react",
    "vue": "vuedotjs",
    "angular": "angular",
    "next.js": "nextdotjs",
    "nextjs": "nextdotjs",
    "svelte": "svelte",
    "express": "express",
    "node.js": "nodedotjs",
    "nodejs": "nodedotjs",
    
    # Databases
    "postgresql": "postgresql",
    "postgres": "postgresql",
    "mysql": "mysql",
    "mongodb": "mongodb",
    "redis": "redis",
    "sqlite": "sqlite",
    "firebase": "firebase",
    
    # Cloud & Infrastructure
    "aws": "amazonaws",
    "azure": "microsoftazure",
    "gcp": "googlecloud",
    "docker": "docker",
    "kubernetes": "kubernetes",
    "railway": "railway",
    "vercel": "vercel",
    "netlify": "netlify",
    "heroku": "heroku",
    
    # Tools & Libraries
    "git": "git",
    "github": "github",
    "gitlab": "gitlab",
    "celery": "celery",
    "htmx": "htmx",
    "tailwind": "tailwindcss",
    "bootstrap": "bootstrap",
    "sass": "sass",
    "webpack": "webpack",
    "vite": "vite",
    "discord": "discord",
}



#region Template tags
@register.filter
def tech_icon_name(tech_name: str) -> str:
    """
    Convert a technology name to its icon identifier.
    
    Args:
        tech_name: The name of the technology (e.g., "Python", "Django")
        
    Returns:
        The icon identifier for use with icon systems like Simple Icons
        
    Example:
        {{ "Python"|tech_icon_name }}  -> "python"
        {{ "Next.js"|tech_icon_name }} -> "nextdotjs"
    """
    normalized = tech_name.strip().lower()
    return TECH_ICON_MAP.get(normalized, normalized.replace(" ", "").replace(".", ""))


@register.filter
def tech_icon_svg_url(tech_name: str) -> str:
    """
    Get the URL for a technology icon (local static file or CDN fallback).
    
    Defaults to using local SVG files from core/static/core/svg/.
    Falls back to Simple Icons CDN if the local file doesn't exist.
    
    Args:
        tech_name: The name of the technology
        
    Returns:
        URL for the SVG icon
        
    Examples:
        {{ "Python"|tech_icon_svg_url }}
        -> If core/static/core/svg/python.svg exists: "/static/core/svg/python.svg"
        -> Otherwise: "https://cdn.simpleicons.org/python"
    """
    import os
    from django.conf import settings
    
    icon_name = tech_icon_name(tech_name)
    
    # Check if local SVG file exists
    local_svg_path = f"core/svg/{icon_name}.svg"
    full_path = os.path.join(settings.BASE_DIR, "core", "static", local_svg_path)
    
    if os.path.exists(full_path):
        return static(local_svg_path)
    
    # Fallback to CDN if local file doesn't exist
    return f"https://cdn.simpleicons.org/{icon_name}"


@register.filter
def tech_icon_img(tech_name: str, css_class: str = "") -> str:
    """
    Generate an <img> tag for a technology icon.
    
    Defaults to using local SVG files from core/static/core/svg/.
    
    Args:
        tech_name: The name of the technology
        css_class: Optional CSS class to apply to the img tag
        
    Returns:
        HTML img tag with the icon
        
    Example:
        {{ "Python"|tech_icon_img:"icon" }}
        -> <img src="..." alt="Python" class="icon">
    """
    url = tech_icon_svg_url(tech_name)
    class_attr = f' class="{css_class}"' if css_class else ""
    return mark_safe(f'<img src="{url}" alt="{tech_name}"{class_attr}>')


@register.simple_tag
def tech_stack_icons(tech_string: str, css_class: str = "", tag: str = "img") -> str:
    """
    Convert a comma-separated tech stack string into a list of icon elements.
    
    Args:
        tech_string: Comma-separated technology names (e.g., "Python,Django,Railway")
        css_class: Optional CSS class to apply to each icon
        tag: Type of output - "img" for <img> tags, "url" for just URLs, "name" for icon names
        
    Returns:
        HTML string with icons for each technology
        
    Example:
        {% tech_stack_icons "Python,Django,Railway" css_class="tech-icon" %}
        
        {% tech_stack_icons project.tech_stack css_class="tech-icon" tag="img" %}
    """
    if not tech_string:
        return ""
    
    technologies = [t.strip() for t in tech_string.split(",") if t.strip()]
    
    if tag == "url":
        return " ".join(tech_icon_svg_url(tech) for tech in technologies)
    elif tag == "name":
        return " ".join(tech_icon_name(tech) for tech in technologies)
    else:  # default to img
        icons = [tech_icon_img(tech, css_class) for tech in technologies]
        return mark_safe("".join(icons))


@register.inclusion_tag("core/components/tech_icon.html")
def tech_icon(tech_name: str, css_class: str = "tech-icon"):
    """
    Render a technology icon using a template component.
    
    Defaults to using local SVG files from core/static/core/svg/.
    
    Args:
        tech_name: The name of the technology
        css_class: CSS class to apply to the icon
        
    Returns:
        Context for rendering the icon template
        
    Examples:
        {% tech_icon "Python" %}
        {% tech_icon "Django" css_class="tech-badge" %}
    """
    return {
        "tech_name": tech_name,
        "icon_url": tech_icon_svg_url(tech_name),
        "css_class": css_class,
    }


@register.filter
def split(value: str, separator: str = ",") -> list[str]:
    """
    Split a string by a separator.
    
    Args:
        value: The string to split
        separator: The separator to use (default: comma)
        
    Returns:
        List of strings
        
    Example:
        {{ "Python,Django,Railway"|split:"," }}
    """
    if not value:
        return []
    return [item.strip() for item in value.split(separator) if item.strip()]
#endregion Template tags
