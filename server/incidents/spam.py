"""Spam protection for anonymous emergency reports (decided 28 Nov).

Each network gets a counter in Django's cache. The address is hashed, so it is never stored.
The project uses Django's default in-memory cache, so each server process counts on its
own and the counts reset when the app restarts. That's acceptable for v1.
"""
import hashlib

from django.core.cache import cache

from .models import DispatchSettings


def client_ip(request):
    """The reporter's address. On Render, Cloudflare puts the real one in CF-Connecting-IP."""
    return request.META.get("HTTP_CF_CONNECTING_IP") or request.META.get("REMOTE_ADDR", "")


def _key(request):
    return "anon-reports:" + hashlib.sha256(client_ip(request).encode()).hexdigest()


def take_report_slot(request):
    """Count this anonymous report before it is saved. False if the network is over its limit.

    Counting first, with the cache's atomic add / incr, means reports sent at the same
    moment can't all pass the check before any of them is counted (review on #32).
    A limit of 0 turns it off. The window starts at this network's first report.
    """
    rules = DispatchSettings.load()
    if rules.anonymous_report_limit == 0:
        return True
    key = _key(request)
    timeout = rules.anonymous_report_window_minutes * 60
    if cache.add(key, 1, timeout=timeout):
        count = 1
    else:
        try:
            count = cache.incr(key)
        except ValueError:  # it expired a moment ago
            cache.add(key, 1, timeout=timeout)
            count = 1
    return count <= rules.anonymous_report_limit


def give_back_slot(request):
    """Undo take_report_slot() for a form that wasn't valid, so mistakes don't use up the limit."""
    if DispatchSettings.load().anonymous_report_limit == 0:
        return
    try:
        cache.decr(_key(request))
    except ValueError:  # it expired meanwhile
        pass
