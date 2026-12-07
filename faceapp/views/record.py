from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from ..models import Person, RecognizeLog
from ..utils.face import RESULT_MESSAGES
from ..utils.response import ok

VALID_RESULTS = {key for key, _ in RecognizeLog.RESULT_CHOICES}


def _filtered(request):
    """记录页与导出共用的筛选逻辑。"""
    keyword = (request.GET.get("q") or "").strip()
    result = (request.GET.get("result") or "").strip()
    start = (request.GET.get("start") or "").strip()
    end = (request.GET.get("end") or "").strip()

    queryset = RecognizeLog.objects.select_related("person", "operator")
    if keyword:
        queryset = queryset.filter(
            Q(person__name__icontains=keyword)
            | Q(person__code__icontains=keyword)
            | Q(person__department__icontains=keyword)
        )
    if result in VALID_RESULTS:
        queryset = queryset.filter(result=result)
    if start:
        queryset = queryset.filter(created_at__date__gte=start)
    if end:
        queryset = queryset.filter(created_at__date__lte=end)
    return queryset.order_by("-id")


@login_required
@require_GET
def record_list(request):
    try:
        page = max(1, int(request.GET.get("page", 1)))
    except ValueError:
        page = 1
    try:
        size = min(100, max(1, int(request.GET.get("size", 10))))
    except ValueError:
        size = 10

    queryset = _filtered(request)
    total = queryset.count()
    start = (page - 1) * size

    rows = []
    for log in queryset[start:start + size]:
        rows.append({
            "id": log.id,
            "person": (
                {
                    "code": log.person.code,
                    "name": log.person.name,
                    "department": log.person.department,
                }
                if log.person else None
            ),
            "result": log.result,
            "result_text": RESULT_MESSAGES.get(log.result, log.get_result_display()),
            "distance": round(log.distance, 4) if log.distance is not None else None,
            "image_url": log.image.url if log.image else "",
            "operator": log.operator.username if log.operator else "-",
            "created_at": log.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        })

    return ok({
        "total": total,
        "page": page,
        "size": size,
        "pages": (total + size - 1) // size,
        "rows": rows,
    })


@login_required
@require_GET
def record_export(request):
    """选做 S4：按当前筛选条件导出 Excel。"""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    queryset = _filtered(request)[:5000]

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "识别记录"
    headers = ["记录ID", "编号", "姓名", "部门", "结果", "人脸距离", "操作账号", "识别时间"]
    sheet.append(headers)

    header_fill = PatternFill("solid", fgColor="DCE6F1")
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for log in queryset:
        sheet.append([
            log.id,
            log.person.code if log.person else "",
            log.person.name if log.person else "",
            log.person.department if log.person else "",
            RESULT_MESSAGES.get(log.result, log.get_result_display()),
            round(log.distance, 4) if log.distance is not None else "",
            log.operator.username if log.operator else "",
            log.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        ])

    widths = [10, 14, 12, 14, 22, 12, 14, 20]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width

    stamp = timezone.now().strftime("%Y%m%d%H%M%S")
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="records_{stamp}.xlsx"'
    workbook.save(response)
    return response