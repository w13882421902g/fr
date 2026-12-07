"""1:1 比对：给两张照片，算人脸距离并给出判定。

用法：
    python scripts/verify_match.py photos/P001.jpg photos/P001_test.jpg
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "simpleface.settings")

import django  # noqa: E402

django.setup()

import numpy as np  # noqa: E402
import face_recognition  # noqa: E402
from django.conf import settings  # noqa: E402

from faceapp.utils.face import analyze  # noqa: E402


def embedding_of(path):
    with open(path, "rb") as fh:
        result = analyze(fh)
    if result["result"] != "ok":
        raise SystemExit(f"{Path(path).name} 不可用：{result['message']}")
    return np.array(result["embedding"], dtype=np.float64)


def main():
    if len(sys.argv) < 3:
        print("用法：python scripts/verify_match.py <图片A> <图片B>")
        sys.exit(1)

    a_path, b_path = sys.argv[1], sys.argv[2]
    for path in (a_path, b_path):
        if not Path(path).exists():
            raise SystemExit(f"文件不存在：{path}")

    distance = float(face_recognition.face_distance(
        [embedding_of(a_path)], embedding_of(b_path)
    )[0])

    match_threshold = settings.FACE_MATCH_THRESHOLD
    low_threshold = settings.FACE_LOW_THRESHOLD

    if distance <= match_threshold:
        verdict = "判定为同一人（识别成功）"
    elif distance <= low_threshold:
        verdict = "相似度偏低，需要人工复核"
    else:
        verdict = "判定为不同人（未查询到）"

    print(f"图片 A：{Path(a_path).name}")
    print(f"图片 B：{Path(b_path).name}")
    print(f"人脸距离：{distance:.4f}")
    print(f"阈值：成功 ≤ {match_threshold}，复核 ≤ {low_threshold}")
    print(f"结论：{verdict}")


if __name__ == "__main__":
    main()