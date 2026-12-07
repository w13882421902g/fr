"""视图：登录、注册录入、人脸识别抓拍、结果展示、记录列表、管理员管理。"""
import base64
import io
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.files.base import ContentFile
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404

from . import face_service
from .models import Person, RecognizeRecord

logger = logging.getLogger(__name__)
User = get_user_model()


# ---------- 1. 登录 ----------
def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("fr:recognize")
        messages.error(request, "用户名或密码错误")
    return render(request, "login.html")


def logout_view(request):
    logout(request)
    return redirect("fr:login")


# ---------- 2. 人员注册/录入（选文件 或 摄像头拍照） ----------
def _decode_camera_image(data_url: str):
    """把拍照得到的 data URL 解码为字节；非法输入返回 None。"""
    if not data_url or "," not in data_url:
        return None
    _, b64 = data_url.split(",", 1)
    try:
        return base64.b64decode(b64)
    except ValueError:
        return None


@login_required
def enroll_view(request):
    persons = Person.objects.all()
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        employee_no = request.POST.get("employee_no", "").strip()
        upload = request.FILES.get("photo")
        camera_data_url = request.POST.get("camera_image", "")

        # 优先文件上传；否则取摄像头拍照
        if upload is not None:
            raw = upload.read()
            photo_name = upload.name
        elif camera_data_url:
            raw = _decode_camera_image(camera_data_url)
            if raw is None:
                messages.error(request, "拍照图片解码失败，请重试")
                return render(request, "enroll.html", {"persons": persons})
            photo_name = f"camera_{employee_no}.jpg"
        else:
            raw = None
            photo_name = None

        if not (name and employee_no and raw):
            messages.error(request, "姓名、工号/学号、库底照片（上传或拍照）均为必填")
            return render(request, "enroll.html", {"persons": persons})

        try:
            encoding = face_service.extract_encoding(raw)
            if encoding is None:
                messages.error(request, "照片中未检测到人脸，请换一张清晰正面照或重新拍照")
                return render(request, "enroll.html", {"persons": persons})

            person = Person(
                name=name,
                employee_no=employee_no,
                encoding=face_service.encode_to_str(encoding),
            )
            person.photo.save(photo_name, ContentFile(raw), save=False)
            person.save()

            messages.success(request, f"已登记 {person.name}")
            return redirect("fr:enroll")
        except Exception as exc:  # face_recognition 未安装/读图失败等
            logger.exception("登记失败")
            messages.error(request, f"登记失败：{exc}")
    return render(request, "enroll.html", {"persons": persons})


# ---------- 3. 人脸识别（摄像头抓拍页） ----------
@login_required
def recognize_view(request):
    return render(request, "recognize.html")


# ---------- 4. 后台比对接口（被抓拍页 JS 调用） ----------
@login_required
def recognize_api(request):
    if request.method != "POST":
        return HttpResponseBadRequest("仅支持 POST")

    data_url = request.POST.get("image", "")
    if not data_url or "," not in data_url:
        return JsonResponse({"ok": False, "message": "未收到抓拍图片"})

    # data:image/jpeg;base64,xxxx
    header, b64 = data_url.split(",", 1)
    try:
        image_bytes = base64.b64decode(b64)
    except ValueError:
        return JsonResponse({"ok": False, "message": "图片解码失败"})

    # 提取抓拍人脸编码
    try:
        unknown_encoding = face_service.extract_encoding(image_bytes)
    except Exception as exc:
        logger.exception("抓拍人脸提取失败")
        return JsonResponse({"ok": False, "message": f"人脸处理失败：{exc}"})

    if unknown_encoding is None:
        record = RecognizeRecord.objects.create(
            result=RecognizeRecord.RESULT_NO_FACE,
            message="未检测到人脸",
        )
        return JsonResponse({
            "ok": False,
            "result": record.result,
            "message": "未检测到人脸，请正对摄像头重试",
            "record_id": record.id,
        })

    # 与库内所有人逐一比对，取距离最小者
    best_person = None
    best_distance = None
    for person in Person.objects.exclude(encoding=""):
        known = face_service.decode_from_str(person.encoding)
        if known is None:
            continue
        distance = face_service.compare(unknown_encoding, known)
        if best_distance is None or distance < best_distance:
            best_distance = distance
            best_person = person

    threshold = settings.FACE_MATCH_THRESHOLD

    if best_person is not None and face_service.is_match(best_distance):
        record = RecognizeRecord.objects.create(
            person=best_person,
            result=RecognizeRecord.RESULT_MATCH,
            matched_name=best_person.name,
            distance=best_distance,
            message=f"识别成功：{best_person.name}（{best_person.employee_no}）",
        )
        return JsonResponse({
            "ok": True,
            "result": record.result,
            "matched": True,
            "name": best_person.name,
            "employee_no": best_person.employee_no,
            "distance": round(best_distance, 4),
            "threshold": threshold,
            "message": record.message,
            "record_id": record.id,
        })

    # 未匹配上
    note = "库内无匹配人员" if best_person is None else "相似度低于阈值"
    record = RecognizeRecord.objects.create(
        result=RecognizeRecord.RESULT_UNKNOWN,
        distance=best_distance,
        message=note,
    )
    return JsonResponse({
        "ok": False,
        "result": record.result,
        "matched": False,
        "distance": round(best_distance, 4) if best_distance is not None else None,
        "threshold": threshold,
        "message": note,
        "record_id": record.id,
    })


# ---------- 5. 识别记录列表 ----------
@login_required
def records_view(request):
    records = RecognizeRecord.objects.select_related("person")
    return render(request, "records.html", {"records": records})


# ---------- 结果展示页（按记录 id 回看） ----------
@login_required
def result_view(request, record_id):
    record = get_object_or_404(RecognizeRecord, pk=record_id)
    return render(request, "result.html", {"record": record})


# ---------- 6. 管理员管理（仅超级管理员） ----------
def superuser_required(view_func):
    return login_required(user_passes_test(lambda u: u.is_superuser)(view_func))


@superuser_required
def admin_users_view(request):
    users = User.objects.filter(is_superuser=True).order_by("username")

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "create":
            username = request.POST.get("username", "").strip()
            password = request.POST.get("password", "")
            confirm = request.POST.get("confirm", "")

            if not username or not password:
                messages.error(request, "用户名和密码不能为空")
            elif password != confirm:
                messages.error(request, "两次输入的密码不一致")
            elif User.objects.filter(username=username).exists():
                messages.error(request, "该用户名已存在")
            else:
                User.objects.create_superuser(
                    username=username, password=password, email=""
                )
                messages.success(request, f"已创建管理员 {username}")
                return redirect("fr:admin_users")

        elif action == "delete":
            user_id = request.POST.get("user_id")
            target = get_object_or_404(User, pk=user_id, is_superuser=True)
            if target.pk == request.user.pk:
                messages.error(request, "不能删除当前登录的账号")
            else:
                target.delete()
                messages.success(request, f"已删除管理员 {target.username}")
                return redirect("fr:admin_users")

    return render(request, "admin_users.html", {"users": users, "current_id": request.user.pk})
