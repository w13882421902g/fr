import json

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.views.decorators.http import require_POST

from ..models import Department, Person
from ..utils.response import fail, ok

ALLOWED_STATUS = {Person.STATUS_ACTIVE, Person.STATUS_DISABLED}


def _payload(request):
    """兼容两种提交方式：前端 Ajax 的 JSON 和传统表单的 form-data。"""
    content_type = request.content_type or ""
    if "application/json" in content_type:
        try:
            return json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return {}
    return request.POST


def _clean(request):
    """从请求体里取人员字段并做基础校验。"""
    source = _payload(request)
    data = {
        "code": (source.get("code") or "").strip(),
        "name": (source.get("name") or "").strip(),
        "department": (source.get("department") or "").strip(),
        "status": (source.get("status") or Person.STATUS_ACTIVE).strip(),
        "remark": (source.get("remark") or "").strip(),
    }
    if not data["code"]:
        return None, "编号不能为空"
    if len(data["code"]) > 20:
        return None, "编号不能超过 20 个字符"
    if not data["name"]:
        return None, "姓名不能为空"
    if len(data["name"]) > 30:
        return None, "姓名不能超过 30 个字符"
    if not data["department"]:
        return None, "部门不能为空"
    # 部门必须来自部门管理，避免同一部门出现多种写法
    if not Department.objects.filter(name=data["department"]).exists():
        return None, "部门不存在，请先在部门管理中添加"
    if data["status"] not in ALLOWED_STATUS:
        return None, "状态取值不合法"
    if len(data["remark"]) > 200:
        return None, "备注不能超过 200 个字符"
    return data, None


@login_required
def person_list(request):
    """分页 + 搜索的人员列表，供表格渲染使用。"""
    keyword = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()
    try:
        page = max(1, int(request.GET.get("page", 1)))
    except ValueError:
        page = 1
    try:
        size = min(100, max(1, int(request.GET.get("size", 8))))
    except ValueError:
        size = 8

    queryset = Person.objects.annotate(face_count=Count("faces"))
    if keyword:
        queryset = queryset.filter(Q(code__icontains=keyword) | Q(name__icontains=keyword))
    if status in ALLOWED_STATUS:
        queryset = queryset.filter(status=status)

    total = queryset.count()
    start = (page - 1) * size
    rows = []
    for person in queryset.order_by("code")[start:start + size]:
        rows.append({
            "id": person.id,
            "code": person.code,
            "name": person.name,
            "department": person.department,
            "status": person.status,
            "status_text": person.get_status_display(),
            "remark": person.remark,
            "face_count": person.face_count,
            "created_at": person.created_at.strftime("%Y-%m-%d %H:%M"),
        })

    return ok({
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size,
        "rows": rows,
    })


@login_required
@require_POST
def person_create(request):
    data, error = _clean(request)
    if error:
        return fail(error)
    if Person.objects.filter(code=data["code"]).exists():
        return fail(f"编号 {data['code']} 已存在")
    person = Person.objects.create(**data)
    return ok({"id": person.id})


@login_required
@require_POST
def person_update(request, pk):
    try:
        person = Person.objects.get(pk=pk)
    except Person.DoesNotExist:
        return fail("人员不存在", data={"code": 404})

    data, error = _clean(request)
    if error:
        return fail(error)
    if Person.objects.filter(code=data["code"]).exclude(pk=pk).exists():
        return fail(f"编号 {data['code']} 已被占用")

    for field, value in data.items():
        setattr(person, field, value)
    person.save()
    return ok({"id": person.id})


@login_required
@require_POST
def person_delete(request, pk):
    try:
        person = Person.objects.get(pk=pk)
    except Person.DoesNotExist:
        return fail("人员不存在", data={"code": 404})
    # 记录里的 person 是 SET_NULL，删除人员不会连带删掉历史识别记录
    person.delete()
    return ok({"id": pk})