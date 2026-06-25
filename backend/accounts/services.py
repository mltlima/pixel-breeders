from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction


User = get_user_model()


class DuplicateEmailError(Exception):
    pass


def register_user(*, email, password):
    try:
        with transaction.atomic():
            return User.objects.create_user(email=email, password=password)
    except IntegrityError as exc:
        raise DuplicateEmailError from exc


def authenticate_user(*, request, email, password):
    return authenticate(request, username=email, password=password)
