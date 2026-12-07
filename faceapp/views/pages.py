from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render


def login_view(request):
    """登录页。GET 出页面，POST 校验账号密码。"""
    if request.user.is_authenticated:
        return redirect("recognize_page")

    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        user = authenticate(request, username=username, password=password)
        if user is None:
            return render(
                request, "login.html",
                {"error": "账号或密码错误", "username": username},
            )
        login(request, user)
        return redirect("recognize_page")

    return render(request, "login.html")


@login_required
def recognize_page(request):
    return render(
        request, "recognize.html",
        {"thresholds": _thresholds()},
    )


@login_required
def person_page(request):
    return render(request, "persons.html")


@login_required
def record_page(request):
    return render(request, "records.html")


@login_required
def dashboard_page(request):
    return render(request, "dashboard.html")


@login_required
def index(request):
    # 根路径直接进入识别页，省掉一次空白跳转
    return redirect("recognize_page")


def _thresholds():
    from django.conf import settings

    return {
        "match": settings.FACE_MATCH_THRESHOLD,
        "low": settings.FACE_LOW_THRESHOLD,
        "min_size": settings.FACE_MIN_SIZE,
        "max_mb": settings.FACE_MAX_UPLOAD_MB,
    }