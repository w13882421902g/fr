"""单图自检：判断一张图片能不能作为底库照片。

用法：
    python scripts/check_face.py photos/P001.jpg
    python scripts/check_face.py photos/            # 目录批量检查
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "simpleface.settings")

import django  # noqa: E402

django.setup()

from faceapp.utils.face import analyze  # noqa: E402

EXTS = {".jpg", ".jpeg", ".png"}


def check_one(path):
    try:
        with path.open("rb") as fh:
            result = analyze(fh)
    except Exception as exc:  # 文件损坏、非图片等
        return False, f"读取失败：{exc}"

    if result["result"] == "ok":
        left, top, right, bottom = result["box"]
        detail = (
            f"通过，人脸框 ({left},{top})-({right},{bottom})，"
            f"短边 {result['size']}px"
        )
        return True, detail
    return False, result["message"]


def iter_targets(target):
    path = Path(target)
    if path.is_dir():
        return sorted(p for p in path.iterdir() if p.suffix.lower() in EXTS)
    return [path]


def main():
    if len(sys.argv) < 2:
        print("用法：python scripts/check_face.py <图片路径或目录>")
        sys.exit(1)

    targets = iter_targets(sys.argv[1])
    if not targets:
        print("没有找到可检查的图片（支持 jpg / jpeg / png）")
        sys.exit(1)

    passed = 0
    for path in targets:
        if not path.exists():
            print(f"[缺失] {path}")
            continue
        ok, detail = check_one(path)
        flag = "通过" if ok else "不通过"
        print(f"[{flag}] {path.name} - {detail}")
        if ok:
            passed += 1

    print(f"\n合计 {len(targets)} 张，通过 {passed} 张")


if __name__ == "__main__":
    main()