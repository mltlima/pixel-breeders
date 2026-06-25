import json

from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .serializers import LoginSerializer, RegisterSerializer, UserSerializer
from .services import DuplicateEmailError, authenticate_user, register_user


GENERIC_LOGIN_ERROR = "Invalid email or password."
DUPLICATE_EMAIL_ERROR = "A user with this email already exists."


def _parse_json_body(request):
    if not request.body:
        return {}

    try:
        data = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None

    if not isinstance(data, dict):
        return None

    return data


def _user_response(user, *, status=200):
    return JsonResponse(dict(UserSerializer(user).data), status=status)


def csrf_failure(request, reason=""):
    return JsonResponse({"detail": "CSRF verification failed."}, status=403)


@require_GET
@ensure_csrf_cookie
def csrf(request):
    return JsonResponse({"csrfToken": get_token(request)})


@require_POST
def register(request):
    data = _parse_json_body(request)

    if data is None:
        return JsonResponse({"detail": "Invalid JSON."}, status=400)

    serializer = RegisterSerializer(data=data)

    if not serializer.is_valid():
        return JsonResponse({"errors": serializer.errors}, status=400)

    try:
        user = register_user(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )
    except DuplicateEmailError:
        return JsonResponse(
            {"errors": {"email": [DUPLICATE_EMAIL_ERROR]}},
            status=400,
        )

    auth_login(request, user)
    return _user_response(user, status=201)


@require_POST
def login(request):
    data = _parse_json_body(request)

    if data is None:
        return JsonResponse({"detail": "Invalid JSON."}, status=400)

    serializer = LoginSerializer(data=data)

    if not serializer.is_valid():
        return JsonResponse({"detail": GENERIC_LOGIN_ERROR}, status=400)

    user = authenticate_user(
        request=request,
        email=serializer.validated_data["email"],
        password=serializer.validated_data["password"],
    )

    if user is None:
        return JsonResponse({"detail": GENERIC_LOGIN_ERROR}, status=400)

    auth_login(request, user)
    return _user_response(user)


@require_POST
def logout(request):
    auth_logout(request)
    return HttpResponse(status=204)


@require_GET
def me(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "Authentication credentials were not provided."},
            status=401,
        )

    return _user_response(request.user)
