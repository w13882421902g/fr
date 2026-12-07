"""把一整批照片录入底库。

约定：文件名（不含扩展名）等于人员编号，例如 photos/P001.jpg 录给 P001。

用法：
    python scripts/load_face.py photos/
    python scripts/load_face.py photos/P003.jpg      # 只录一张
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "simpleface.settings")

import django  # noqa: E402

django.setup()

from django.core.files import File  # noqa: E402

from faceapp.models import FaceFeature, Person  # noqa: E402
from faceapp.utils.face import analyze  # noqa: E402

EXTS = {".jpg", ".jpeg", ".png"}


def load_one(path):
    code = path.stem
    person = Person.objects.filter(code=code).first()
    if person is None:
        return f"[跳过] {path.name}：没有编号为 {code} 的人员"

    with path.open("rb") as fh:
        result = analyze(fh)
    if result["result"] != "ok":
        return f"[跳过] {path.name}：{result['message']}"

    with path.open("rb") as fh:
        feature = FaceFeature(person=person, embedding=result["embedding"])
        feature.image.save(f"{code}_{len(person.faces.all()) + 1}{path.suffix}", File(fh), save=True)
    return f"[录入] {path.name} → {person.code} {person.name}"


def main():
    if len(sys.argv) < 2:
        print("用法：python scripts/load_face.py <照片目录或单张照片>")
        sys.exit(1)

    target = Path(sys.argv[1])
    if target.is_dir():
        files = sorted(p for p in target.iterdir() if p.suffix.lower() in EXTS)
    else:
        files = [target]

    if not files:
        print("没有找到可录入的图片")
        sys.exit(1)

    done = 0
    for path in files:
        message = load_one(path)
        print(message)
        if message.startswith("[录入]"):
            done += 1

    print(f"\n本次录入 {done} 张，底库现有 {FaceFeature.objects.count()} 张特征")


if __name__ == "__main__":
    main()