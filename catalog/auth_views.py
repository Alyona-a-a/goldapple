from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib.auth.forms import PasswordChangeForm
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
import json
import random

reset_codes = {}


@csrf_exempt
def register(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        body = json.loads(request.body)
        username = body.get("username")
        password = body.get("password")
        email = body.get("email", "")

        if not username or not password:
            return JsonResponse({"error": "Username and password required"}, status=400)

        if User.objects.filter(username=username).exists():
            return JsonResponse({"error": "Username already exists"}, status=400)

        user = User.objects.create_user(
            username=username, password=password, email=email
        )
        return JsonResponse({"message": "User created", "id": user.id}, status=201)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_exempt
def login_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        body = json.loads(request.body)
        username = body.get("username")
        password = body.get("password")

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return JsonResponse({"message": "Logged in", "username": user.username})
        return JsonResponse({"error": "Invalid credentials"}, status=401)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_exempt
def logout_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)
    logout(request)
    return JsonResponse({"message": "Logged out"})


@csrf_exempt
def change_password(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    if not request.user.is_authenticated:
        return JsonResponse({"error": "Login required"}, status=401)

    try:
        body = json.loads(request.body)
        old_password = body.get("old_password")
        new_password = body.get("new_password")

        if not old_password or not new_password:
            return JsonResponse(
                {"error": "Both old and new passwords required"}, status=400
            )

        if not request.user.check_password(old_password):
            return JsonResponse({"error": "Old password is incorrect"}, status=400)

        request.user.set_password(new_password)
        request.user.save()
        update_session_auth_hash(request, request.user)
        return JsonResponse({"message": "Password changed"})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_exempt
def password_reset_request(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        body = json.loads(request.body)
        email = body.get("email")

        if not email:
            return JsonResponse({"error": "Email required"}, status=400)

        user = User.objects.filter(email=email).first()
        if not user:
            return JsonResponse({"error": "User with this email not found"}, status=404)

        code = str(random.randint(100000, 999999))
        reset_codes[email] = code

        return JsonResponse({"message": "Reset code sent", "code": code})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_exempt
def password_reset_confirm(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        body = json.loads(request.body)
        email = body.get("email")
        code = body.get("code")
        new_password = body.get("new_password")

        if not email or not code or not new_password:
            return JsonResponse(
                {"error": "Email, code and new_password required"}, status=400
            )

        if reset_codes.get(email) != code:
            return JsonResponse({"error": "Invalid code"}, status=400)

        user = User.objects.filter(email=email).first()
        if not user:
            return JsonResponse({"error": "User not found"}, status=404)

        user.set_password(new_password)
        user.save()
        reset_codes.pop(email, None)
        return JsonResponse({"message": "Password reset successful"})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)
