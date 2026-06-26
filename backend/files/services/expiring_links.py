from django.conf import settings
from django.core import signing


DOWNLOAD_LINK_PURPOSE = "download"
DOWNLOAD_LINK_SALT = "files.expiring-download-link.v1"


def create_download_link_token(*, file_id, user_id):
    payload = {
        "file_id": str(file_id),
        "user_id": str(user_id),
        "purpose": DOWNLOAD_LINK_PURPOSE,
    }
    return signing.dumps(payload, salt=DOWNLOAD_LINK_SALT)


def resolve_download_link_token(token):
    try:
        payload = signing.loads(
            token,
            salt=DOWNLOAD_LINK_SALT,
            max_age=settings.EXPIRING_DOWNLOAD_LINK_TTL_SECONDS,
        )
    except signing.BadSignature:
        return None

    if not _is_valid_download_payload(payload):
        return None

    return payload


def _is_valid_download_payload(payload):
    return (
        isinstance(payload, dict)
        and set(payload.keys()) == {"file_id", "user_id", "purpose"}
        and isinstance(payload["file_id"], str)
        and isinstance(payload["user_id"], str)
        and payload["purpose"] == DOWNLOAD_LINK_PURPOSE
    )
