from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.views.decorators.http import require_GET

from ..models import Person, RecognizeLog
from ..utils.face import RESULT_MESSAGES
from ..utils.response import ok

# 趋势图固定展示最近 7 天（含今天），四项指标只看今天
DAYS = 7


@login_required
@require_GET
def dashboard_data(request):
    # USE_TZ = False，now() 已是本地时间，不能再走 localtime()
    today = timezone.now().date()
    today_qs = RecognizeLog.objects.filter(created_at__date=today)

    # ---- 今日四项指标 ----
    total = today_qs.count()
    success = today_qs.filter(result=RecognizeLog.RESULT_SUCCESS).count()
    failed = total - success
    rate = round(success / total * 100, 1) if total else 0.0

    # ---- 今日结果分布：六种结果全部出现，没有的补 0 ----
    today_map = {
        row["result"]: row["count"]
        for row in today_qs.values("result").annotate(count=Count("id"))
    }
    distribution = [
        {
            "result": key,
            "label": RESULT_MESSAGES[key],
            "count": today_map.get(key, 0),
        }
        for key, _ in RecognizeLog.RESULT_CHOICES
    ]

    # ---- 近 7 天识别次数（柱状） ----
    start = today - timedelta(days=DAYS - 1)
    week_qs = RecognizeLog.objects.filter(created_at__date__gte=start)
    week_map = {
        row["day"]: row["count"]
        for row in week_qs.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(count=Count("id"))
    }
    labels, counts = [], []
    for offset in range(DAYS):
        day = start + timedelta(days=offset)
        labels.append(day.strftime("%m-%d"))
        counts.append(week_map.get(day, 0))

    # ---- 附加：近 7 天成功次数排行（规范外） ----
    ranking = [
        {
            "code": row["person__code"],
            "name": row["person__name"],
            "department": row["person__department"],
            "count": row["count"],
        }
        for row in week_qs.filter(result=RecognizeLog.RESULT_SUCCESS, person__isnull=False)
        .values("person__code", "person__name", "person__department")
        .annotate(count=Count("id"))
        .order_by("-count")[:8]
    ]

    return ok({
        "days": DAYS,
        "range": {
            "today": today.strftime("%Y-%m-%d"),
            "start": start.strftime("%Y-%m-%d"),
            "end": today.strftime("%Y-%m-%d"),
        },
        "today": {
            "total": total,
            "success": success,
            "failed": failed,
            "rate": rate,
        },
        "distribution": distribution,
        "week": {"labels": labels, "counts": counts},
        "persons": Person.objects.count(),
        "ranking": ranking,
    })