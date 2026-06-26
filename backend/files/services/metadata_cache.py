import logging
import time

from django.conf import settings
from django.core.cache import cache


logger = logging.getLogger(__name__)
_cache_disabled_until = 0.0


def file_list_cache_key(user_id):
    return f"files:list:v1:user:{user_id}"


def get_cached_file_list(user_id):
    if _cache_is_temporarily_disabled():
        return None

    key = file_list_cache_key(user_id)

    try:
        return cache.get(key)
    except Exception:
        logger.exception("File list cache get failed for user %s.", user_id)
        _disable_cache_temporarily()
        return None


def set_cached_file_list(user_id, payload):
    if _cache_is_temporarily_disabled():
        return

    key = file_list_cache_key(user_id)

    try:
        cache.set(key, payload, timeout=settings.FILE_LIST_CACHE_TTL_SECONDS)
    except Exception:
        logger.exception("File list cache set failed for user %s.", user_id)
        _disable_cache_temporarily()


def invalidate_file_list_cache(user_id):
    if _cache_is_temporarily_disabled():
        _disable_cache_temporarily()
        return

    key = file_list_cache_key(user_id)

    try:
        cache.delete(key)
    except Exception:
        logger.exception("File list cache delete failed for user %s.", user_id)
        _disable_cache_temporarily()


def reset_file_list_cache_backoff():
    global _cache_disabled_until

    _cache_disabled_until = 0.0


def _cache_is_temporarily_disabled():
    return time.monotonic() < _cache_disabled_until


def _disable_cache_temporarily():
    global _cache_disabled_until

    ttl_seconds = max(int(settings.FILE_LIST_CACHE_TTL_SECONDS), 1)
    _cache_disabled_until = max(_cache_disabled_until, time.monotonic() + ttl_seconds)
