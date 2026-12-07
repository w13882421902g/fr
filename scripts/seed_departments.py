"""单独把演示部门写入 department 表（不动人员与人脸数据）。

用法（在 simple-face 目录下）：
    python scripts/seed_departments.py
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "simpleface.settings")

import django  # noqa: E402

django.setup()

from faceapp.models import Department, Person  # noqa: E402

# 现有人员档案里出现的部门，按常见顺序排好
BASE = [
    ("市场部", 10),
    ("技术部", 20),
    ("人事部", 30),
    ("财务部", 40),
    ("行政部", 50),
    ("运营部", 60),
    ("客服部", 70),
]


def main():
    created = 0
    for name, sort in BASE:
        _, is_new = Department.objects.get_or_create(name=name, defaults={"sort": sort})
        created += 1 if is_new else 0

    # 兜底：人员表里出现过但字典里没有的部门，一并补上
    extra = []
    for name in Person.objects.values_list("department", flat=True).distinct():
        name = (name or "").strip()
        if name and not Department.objects.filter(name=name).exists():
            Department.objects.create(name=name, sort=200)
            extra.append(name)

    print(f"新建部门 {created} 个")
    if extra:
        print("补录历史部门：" + "、".join(extra))
    print("当前部门：")
    for item in Department.objects.all():
        count = Person.objects.filter(department=item.name).count()
        print(f"  {item.name}（排序 {item.sort}，{count} 人，{'启用' if item.is_active else '停用'}）")


if __name__ == "__main__":
    main()