"""Template tags for the report screens' English / Urdu text (incidents/translations.py).

The view puts the page language in the context as page_lang (see views._in_language).
"""
from django import template
from django.utils.html import format_html

from incidents import translations

register = template.Library()


@register.simple_tag(takes_context=True)
def say(context, key, **values):
    """One line in the page's language, e.g. {% say "accepted" center=center.name %}.

    {rescue} and {edhi} become call links; other values are escaped.
    """
    lang = context.get("page_lang", translations.DEFAULT)
    return translations.call_text(translations.texts(lang)[key], lang, **values)


@register.simple_tag(takes_context=True)
def say_attr(context, key):
    """One line as plain text, for HTML attributes: {% say_attr "send" %}.

    Unlike {% say %} it isn't marked safe, so Django escapes it (a " becomes &quot;).
    """
    lang = context.get("page_lang", translations.DEFAULT)
    return translations.texts(lang)[key]


@register.simple_tag(takes_context=True)
def say_link(context, key, url):
    """A link whose text is one line, e.g. the "log in" link inside a sentence."""
    lang = context.get("page_lang", translations.DEFAULT)
    return format_html('<a href="{}">{}</a>', url, translations.texts(lang)[key])


@register.simple_tag
def ltr(value):
    """Keep a date, time or number left to right inside an Urdu sentence ("4:49 PM", not "PM 4:49")."""
    return format_html('<bdi dir="ltr">{}</bdi>', value)


@register.simple_tag(takes_context=True)
def choice_label(context, kind, value):
    """A stored choice in the page's language: {% choice_label "victim" report.victim_status %}."""
    lang = context.get("page_lang", translations.DEFAULT)
    table = {"victim": translations.VICTIM_STATUS, "outcome": translations.OUTCOME}[kind]
    return table.get(lang, table["en"]).get(value, value)
