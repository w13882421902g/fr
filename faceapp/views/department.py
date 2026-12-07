import json

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.views.decorators.http import require_POST

from ..models import Department, Person
from ..utils.response import fail, ok


def _payload(request):
    if "application/json" in (request.content_type or ""):
        try:
            return json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return {}
    return request.POST


def _clean(request):
    source = _payload(request)
    name = (source.get("name") or "").strip()
    raw_sort = source.get("sort")
    remark = (source.get("remark") or "").strip()
    is_active = source.get("is_active")

    if not name:
        return None, "部门名称不能为空"
    if len(name) > 50:
        return None, "部门名称不能超过 50 个字符"
    if len(remark) > 200:
        return None, "备注不能超过 200 个字符"

    sort = 100
    if raw_sort not in (None, ""):
        try:
            sort = int(raw_sort)
        except (TypeError, ValueError):
            return None, "排序必须是整数"

    if is_active in (True, "true", "True", "1", 1, "on"):
        active = True
    elif is_active in (False, "false", "False", "0", 0, "off"):
        active = False
    else:
        active = True

    return {"name": name, "sort": sort, "remark": remark, "is_active": active}, None


@login_required
def department_page(request):
    from django.shortcuts import render

    return render(request, "departments.html")


@login_required
def department_options(request):
    """给人员表单用的轻量下拉数据，只返回启用的部门。"""
    rows = [
        {"id": item.id, "name": item.name}
        for item in Department.objects.filter(is_active=True)
    ]
    return ok({"rows": rows})


@login_required
def department_list(request):
    keyword = (request.GET.get("q") or "").strip()
    try:
        page = max(1, int(request.GET.get("page", 1)))
    except ValueError:
        page = 1
    try:
        size = min(100, max(1, int(request.GET.get("size", 10))))
    except ValueError:
        size = 10

    queryset = Department.objects.all()
    if keyword:
        queryset = queryset.filter(Q(name__icontains=keyword) | Q(remark__icontains=keyword))

    total = queryset.count()
    start = (page - 1) * size
    # 人员按部门名关联的是字符串字段，这里逐行统计（单页最多 100 条）
    counts = dict(
        Person.objects.values("department").annotate(total=Count("id"))
        .values_list("department", "total")
    )
    rows = []
    for item in queryset.order_by("sort", "id")[start:start + size]:
        rows.append({
            "id": item.id,
            "name": item.name,
            "sort": item.sort,
            "is_active": item.is_active,
            "remark": item.remark,
            "person_count": counts.get(item.name, 0),
            "created_at": item.created_at.strftime("%Y-%m-%d %H:%M"),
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
def department_create(request):
    data, error = _clean(request)
    if error:
        return fail(error)
    if Department.objects.filter(name=data["name"]).exists():
        return fail(f"部门 {data['name']} 已存在")
    item = Department.objects.create(**data)
    return ok({"id": item.id, "name": item.name})


@login_required
@require_POST
def department_update(request, pk):
    try:
        item = Department.objects.get(pk=pk)
    except Department.DoesNotExist:
        return fail("部门不存在", data={"code": 404})

    data, error = _clean(request)
    if error:
        return fail(error)
    if Department.objects.filter(name=data["name"]).exclude(pk=pk).exists():
        return fail(f"部门 {data['name']} 已存在")

    old_name = item.name
    for field, value in data.items():
        setattr(item, field, value)
    item.save()

    # 改名时同步更新人员档案，避免历史数据对不上
    moved = 0
    if old_name != item.name:
        moved = Person.objects.filter(department=old_name).update(department=item.name)

    return ok({"id": item.id, "name": item.name, "moved": moved})


@login_required
@require_POST
def department_delete(request, pk):
    try:
        item = Department.objects.get(pk=pk)
    except Department.DoesNotExist:
        return fail("部门不存在", data={"code": 404})

    used = Person.objects.filter(department=item.name).count()
    if used:
        return fail(f"该部门下还有 {used} 名人员，请先调整人员部门再删除")

    name = item.name
    item.delete()
    return ok({"name": name})