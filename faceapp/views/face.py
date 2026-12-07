from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.views.decorators.http import require_POST

from ..models import FaceFeature, Person, RecognizeLog
from ..utils import face as face_utils
from ..utils.response import fail, ok


def _person_payload(person):
    """统一的比对结果结构，识别接口和记录接口共用。"""
    if person is None:
        return None
    return {
        "id": person.id,
        "code": person.code,
        "name": person.name,
        "department": person.department,
    }


@login_required
@require_POST
def face_register(request, pk):
    """给指定人员录入一张人脸。服务端必须重新检测，不能信前端。"""
    try:
        person = Person.objects.get(pk=pk)
    except Person.DoesNotExist:
        return fail("人员不存在", data={"code": 404})

    uploaded = request.FILES.get("image")
    error = face_utils.validate_upload(uploaded)
    if error:
        return fail(error)

    analysis = face_utils.analyze(uploaded)
    if analysis["result"] != "ok":
        # 附带 result 方便前端按类型着色，但 message 才是给用户看的
        return fail(analysis["message"], data={"result": analysis["result"]})

    uploaded.seek(0)
    # 规范要求：重新录入即覆盖旧特征，一人始终只保留一份最新底库
    old_features = list(person.faces.all())
    replaced = len(old_features)
    FaceFeature.objects.filter(person=person).delete()
    for old in old_features:
        if old.image:
            old.image.delete(save=False)

    feature = FaceFeature.objects.create(
        person=person,
        image=uploaded,
        embedding=analysis["embedding"],
    )
    return ok({
        "person": _person_payload(person),
        "face_id": feature.id,
        "face_count": person.faces.count(),
        "replaced": replaced,
        "box": analysis.get("box"),
    })


@login_required
@require_POST
def face_delete(request, pk):
    try:
        feature = FaceFeature.objects.select_related("person").get(pk=pk)
    except FaceFeature.DoesNotExist:
        return fail("人脸特征不存在", data={"code": 404})
    person_id = feature.person_id
    feature.delete()
    left = FaceFeature.objects.filter(person_id=person_id).count()
    return ok({"person_id": person_id, "face_count": left})


@login_required
@require_POST
def recognize(request):
    """单帧识别：检测 → 比对 → 落记录。四种结果都要写库。"""
    uploaded = request.FILES.get("image")
    error = face_utils.validate_upload(uploaded)
    if error:
        return fail(error)

    uploaded.seek(0)

    # 先落一份抓拍原图，无论识别结果如何都留痕
    log = RecognizeLog(image=uploaded, operator=request.user, result="")
    log.save()  # image 字段已经写入磁盘

    # 之后重新用磁盘文件做检测，避免流被读过一次
    with log.image.open("rb") as fh:
        analysis = face_utils.analyze(fh)

    data = {
        "result": analysis["result"],
        "message": analysis["message"],
        "distance": None,
        "similarity": None,
        "person": None,
        "threshold": None,
    }

    if analysis["result"] == "ok":
        from django.conf import settings

        data["threshold"] = settings.FACE_MATCH_THRESHOLD
        outcome = face_utils.match(analysis["embedding"])
        data["result"] = outcome["result"]
        data["message"] = face_utils.RESULT_MESSAGES[outcome["result"]]
        data["distance"] = (
            round(outcome["distance"], 4) if outcome["distance"] is not None else None
        )
        # 相似度 = (1 - 距离) × 100，界面直接展示百分比
        data["similarity"] = (
            round(max(0.0, 1 - outcome["distance"]) * 100, 1)
            if outcome["distance"] is not None
            else None
        )
        data["person"] = _person_payload(outcome["person"])
        log.person = outcome["person"]
        log.distance = outcome["distance"]

    log.result = data["result"]
    log.save(update_fields=["person", "distance", "result"])

    data["log_id"] = log.id
    data["image_url"] = log.image.url
    data["created_at"] = log.created_at.strftime("%Y-%m-%d %H:%M:%S")
    return ok(data)


@login_required
def person_faces(request, pk):
    """人员详情里展示已录入的人脸，供删除操作使用。"""
    try:
        person = Person.objects.annotate(total=Count("faces")).get(pk=pk)
    except Person.DoesNotExist:
        return fail("人员不存在", data={"code": 404})

    rows = [
        {
            "id": item.id,
            "image_url": item.image.url,
            "created_at": item.created_at.strftime("%Y-%m-%d %H:%M"),
        }
        for item in person.faces.all()
    ]
    return ok({"person": _person_payload(person), "faces": rows})