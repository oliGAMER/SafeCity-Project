"""Spam protection for anonymous emergency reports (decided 28 Nov).

Each network gets a counter in Django's cache. The address is hashed, so it is never stored.
"""
import hashlib

from django.core.cache import cache

from .models import DispatchSettings


def client_ip(request):
    """The reporter's address. On Render, Cloudflare puts the real one in CF-Connecting-IP."""
    return request.META.get("HTTP_CF_CONNECTING_IP") or request.META.get("REMOTE_ADDR", "")


def _key(request):
    return "anon-reports:" + hashlib.sha256(client_ip(request).encode()).hexdigest()


def over_limit(request):
    """True if this network has used up its anonymous reports. A limit of 0 turns it off."""
    rules = DispatchSettings.load()
    return rules.anonymous_report_limit > 0 and cache.get(_key(request), 0) >= rules.anonymous_report_limit


def count_report(request):
    """Count one anonymous report. The window starts at this network's first report."""
    rules = DispatchSettings.load()
    if rules.anonymous_report_limit == 0:
        return
    key = _key(request)
    if cache.add(key, 1, timeout=rules.anonymous_report_window_minutes * 60):
        return
    try:
        cache.incr(key)
    except ValueError:  # it expired a moment ago
        cache.add(key, 1, timeout=rules.anonymous_report_window_minutes * 60)
