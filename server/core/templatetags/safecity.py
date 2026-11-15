from django import template
from django.urls import reverse

register = template.Library()


@register.inclusion_tag("core/partials/nav_link.html", takes_context=True)
def nav_link(context, view_name, label, icon, *also_active):
    """Sidebar link that highlights itself on its own page and on any view in `also_active`."""
    match = context["request"].resolver_match
    current = match.view_name if match else ""
    return {
        "href": reverse(view_name),
        "label": label,
        "icon": icon,
        "active": current == view_name or current in also_active,
    }
