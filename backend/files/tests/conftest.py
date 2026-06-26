import pytest
from django.core.cache import cache
from files.services import metadata_cache


@pytest.fixture(autouse=True)
def clear_file_cache_between_tests():
    metadata_cache.reset_file_list_cache_backoff()

    try:
        cache.clear()
    except Exception:
        pass

    yield

    metadata_cache.reset_file_list_cache_backoff()

    try:
        cache.clear()
    except Exception:
        pass
