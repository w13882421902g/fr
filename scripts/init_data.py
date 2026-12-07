"""初始化演示数据：账号 + 10 名人员 + 照片底库（photos/ 下同名图片存在时自动录入）。

用法（在 simple-face 目录下）：
    python scripts/init_data.py
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "simpleface.settings")

import django  # noqa: E402

django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.core.files import File  # noqa: E402

from faceapp.models import Department, FaceFeature, Person  # noqa: E402
from faceapp.utils.face import analyze  # noqa: E402

DEPARTMENTS = [
    ("市场部", 10),
    ("技术部", 20),
    ("人事部", 30),
    ("财务部", 40),
    ("行政部", 50),
    ("运营部", 60),
    ("客服部", 70),
]

PERSONS = [
    ("P001", "张三", "市场部"),
    ("P002", "李四", "技术部"),
    ("P003", "王五", "人事部"),
    ("P004", "赵六", "财务部"),
    ("P005", "孙七", "技术部"),
    ("P006", "周八", "行政部"),
    ("P007", "吴九", "市场部"),
    ("P008", "郑十", "运营部"),
    ("P009", "陈一", "客服部"),
    ("P010", "王二", "市场部"),
]

PHOTO_EXT = [".jpg", ".jpeg", ".png"]


def create_users():
    User = get_user_model()
    created = []

    if not User.objects.filter(username="admin").exists():
        User.objects.create_superuser("admin", "admin@example.com", "admin123456")
        created.append("admin/admin123456")

    if not User.objects.filter(username="demo").exists():
        User.objects.create_user("demo", "demo@example.com", "demo123456")
        created.append("demo/demo123456")

    return created


def find_photo(code):
    photos = BASE_DIR / "photos"
    for ext in PHOTO_EXT:
        for name in (code, code.lower(), code.upper()):
            candidate = photos / f"{name}{ext}"
            if candidate.exists():
                return candidate
    return None


def create_departments():
    created = 0
    for name, sort in DEPARTMENTS:
        _, is_new = Department.objects.get_or_create(
            name=name, defaults={"sort": sort}
        )
        if is_new:
            created += 1
    return created


def create_persons():
    stats = {"created": 0, "faces": 0, "missing": []}
    for code, name, department in PERSONS:
        person, is_new = Person.objects.get_or_create(
            code=code,
            defaults={"name": name, "department": department},
        )
        if is_new:
            stats["created"] += 1

        if person.faces.exists():
            continue

        photo = find_photo(code)
        if photo is None:
            stats["missing"].append(code)
            continue

        with photo.open("rb") as fh:
            result = analyze(fh)
        if result["result"] != "ok":
            print(f"  [跳过] {code} 照片不合格：{result['message']}")
            stats["missing"].append(code)
            continue

        with photo.open("rb") as fh:
            feature = FaceFeature(person=person, embedding=result["embedding"])
            feature.image.save(f"{code}{photo.suffix}", File(fh), save=True)
        stats["faces"] += 1

    return stats


def main():
    print("== 初始化账号 ==")
    users = create_users()
    print("  新建账号：" + (", ".join(users) if users else "无（已存在）"))

    print("== 初始化部门 ==")
    print(f"  新增部门 {create_departments()} 个")

    print("== 初始化人员 ==")
    stats = create_persons()
    print(f"  新增人员 {stats['created']} 人，录入人脸 {stats['faces']} 张")
    if stats["missing"]:
        print("  以下编号缺少可用照片，可登录后在人员管理里补充：")
        print("  " + ", ".join(stats["missing"]))

    print("== 完成 ==")
    print(f"  人员总数：{Person.objects.count()}")
    print(f"  人脸特征：{FaceFeature.objects.count()}")
    print("  登录账号：admin / admin123456（管理员），demo / demo123456（普通用户）")


if __name__ == "__main__":
    main()