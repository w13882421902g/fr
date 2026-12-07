import json
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from ..utils.response import fail, ok

User = get_user_model()

MIN_PASSWORD_LEN = 6
USERNAME_RE = re.compile(r"^[\w.@+-]{3,30}$")


def _payload(request):
    """兼容 Ajax 的 JSON 和传统表单两种提交方式。"""
    if "application/json" in (request.content_type or ""):
        try:
            return json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return {}
    return request.POST


def _guard(request):
    """所有账号管理操作只允许 staff 账号调用。"""
    if not request.user.is_staff:
        return fail("只有管理员可以管理账号")
    return None


@login_required
def admin_page(request):
    if not request.user.is_staff:
        # 普通用户直接回识别页，不暴露这个入口
        return redirect("recognize_page")
    return render(request, "admins.html")


@login_required
def admin_list(request):
    denied = _guard(request)
    if denied:
        return denied

    keyword = (request.GET.get("q") or "").strip()
    try:
        page = max(1, int(request.GET.get("page", 1)))
    except ValueError:
        page = 1
    try:
        size = min(100, max(1, int(request.GET.get("size", 10))))
    except ValueError:
        size = 10

    queryset = User.objects.all().order_by("-is_superuser", "username")
    if keyword:
        queryset = queryset.filter(username__icontains=keyword)

    total = queryset.count()
    start = (page - 1) * size
    rows = []
    for user in queryset[start:start + size]:
        rows.append({
            "id": user.id,
            "username": user.username,
            "email": user.email or "",
            "is_superuser": user.is_superuser,
            "is_staff": user.is_staff,
            "is_active": user.is_active,
            "is_self": user.id == request.user.id,
            "last_login": (
                user.last_login.strftime("%Y-%m-%d %H:%M") if user.last_login else "从未登录"
            ),
            "date_joined": user.date_joined.strftime("%Y-%m-%d %H:%M"),
        })

    return ok({
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size,
        "rows": rows,
        "superuser_count": User.objects.filter(is_superuser=True).count(),
    })


@login_required
@require_POST
def admin_create(request):
    denied = _guard(request)
    if denied:
        return denied

    source = _payload(request)
    username = (source.get("username") or "").strip()
    password = source.get("password") or ""
    password2 = source.get("password2") or password
    email = (source.get("email") or "").strip()
    role = (source.get("role") or "staff").strip()

    if not USERNAME_RE.match(username):
        return fail("账号需为 3-30 位，只能包含字母、数字、下划线、点、@、加号或减号")
    if User.objects.filter(username__iexact=username).exists():
        return fail(f"账号 {username} 已存在")
    if len(password) < MIN_PASSWORD_LEN:
        return fail(f"密码至少 {MIN_PASSWORD_LEN} 位")
    if password != password2:
        return fail("两次输入的密码不一致")
    if email and ("@" not in email or email.startswith("@") or email.endswith("@")):
        return fail("邮箱格式不正确")
    if role not in {"staff", "super"}:
        return fail("角色取值不合法")

    if role == "super":
        user = User.objects.create_superuser(username=username, email=email, password=password)
    else:
        # 普通管理员：能进后台管理页面，但没有超级权限
        user = User.objects.create_user(username=username, email=email, password=password)
        user.is_staff = True
        user.save(update_fields=["is_staff"])

    return ok({
        "id": user.id,
        "username": user.username,
        "is_superuser": user.is_superuser,
    })


@login_required
@require_POST
def admin_delete(request, pk):
    denied = _guard(request)
    if denied:
        return denied

    try:
        target = User.objects.get(pk=pk)
    except User.DoesNotExist:
        return fail("账号不存在", data={"code": 404})

    if target.id == request.user.id:
        return fail("不能删除当前登录的账号")
    if target.is_superuser and User.objects.filter(is_superuser=True).count() <= 1:
        return fail("系统至少要保留一个超级管理员")

    username = target.username
    target.delete()
    return ok({"username": username})