import logging

from files.services import metadata_cache


class FakeCache:
    def __init__(self):
        self.store = {}
        self.last_timeout = None

    def get(self, key):
        return self.store.get(key)

    def set(self, key, value, timeout=None):
        self.store[key] = value
        self.last_timeout = timeout

    def delete(self, key):
        self.store.pop(key, None)


class FailingCache:
    def get(self, key):
        raise RuntimeError("cache get failed")

    def set(self, key, value, timeout=None):
        raise RuntimeError("cache set failed")

    def delete(self, key):
        raise RuntimeError("cache delete failed")


def test_file_list_cache_key_is_user_scoped():
    assert metadata_cache.file_list_cache_key(1) == "files:list:v1:user:1"
    assert metadata_cache.file_list_cache_key(1) != metadata_cache.file_list_cache_key(2)


def test_cache_miss_returns_none(monkeypatch):
    monkeypatch.setattr(metadata_cache, "cache", FakeCache())

    assert metadata_cache.get_cached_file_list(1) is None


def test_set_get_returns_metadata(monkeypatch, settings):
    fake_cache = FakeCache()
    payload = [{"id": "file-1", "original_filename": "report.pdf"}]
    settings.FILE_LIST_CACHE_TTL_SECONDS = 42
    monkeypatch.setattr(metadata_cache, "cache", fake_cache)

    metadata_cache.set_cached_file_list(1, payload)

    assert metadata_cache.get_cached_file_list(1) == payload
    assert fake_cache.last_timeout == 42


def test_invalidation_removes_only_that_users_key(monkeypatch):
    fake_cache = FakeCache()
    user_one_payload = [{"id": "file-1"}]
    user_two_payload = [{"id": "file-2"}]
    monkeypatch.setattr(metadata_cache, "cache", fake_cache)

    metadata_cache.set_cached_file_list(1, user_one_payload)
    metadata_cache.set_cached_file_list(2, user_two_payload)
    metadata_cache.invalidate_file_list_cache(1)

    assert metadata_cache.get_cached_file_list(1) is None
    assert metadata_cache.get_cached_file_list(2) == user_two_payload


def test_cache_get_failures_are_swallowed_and_logged(monkeypatch, caplog):
    monkeypatch.setattr(metadata_cache, "cache", FailingCache())

    with caplog.at_level(logging.ERROR):
        result = metadata_cache.get_cached_file_list(1)

    assert result is None
    assert "File list cache get failed for user 1." in caplog.text


def test_cache_set_failures_are_swallowed_and_logged(monkeypatch, caplog):
    monkeypatch.setattr(metadata_cache, "cache", FailingCache())

    with caplog.at_level(logging.ERROR):
        metadata_cache.set_cached_file_list(1, [{"id": "file-1"}])

    assert "File list cache set failed for user 1." in caplog.text


def test_cache_delete_failures_are_swallowed_and_logged(monkeypatch, caplog):
    monkeypatch.setattr(metadata_cache, "cache", FailingCache())

    with caplog.at_level(logging.ERROR):
        metadata_cache.invalidate_file_list_cache(1)

    assert "File list cache delete failed for user 1." in caplog.text
