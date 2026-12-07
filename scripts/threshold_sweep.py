"""选做 S3：阈值实验。

experiments/known/    放"同一个人"的两两比对对，子目录名即人员编号（目录内多张图两两组合）
experiments/unknown/  放"不同人"的比对对，子目录名任意（目录内多张图两两组合）

脚本会输出每组距离，并在 0.30~0.60 之间扫描阈值，给出准确率最高的一档。

用法：
    python scripts/threshold_sweep.py
"""
import itertools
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

from faceapp.utils.face import analyze  # noqa: E402

EXTS = {".jpg", ".jpeg", ".png"}


def embed(path):
    with path.open("rb") as fh:
        result = analyze(fh)
    if result["result"] != "ok":
        print(f"  [跳过] {path.name}：{result['message']}")
        return None
    return np.array(result["embedding"], dtype=np.float64)


def collect(folder):
    """返回 [(距离, 是否同人), ...]"""
    samples = []
    root = BASE_DIR / "experiments" / folder
    if not root.exists():
        return samples

    for group in sorted(root.iterdir()):
        if not group.is_dir():
            continue
        images = [p for p in group.iterdir() if p.suffix.lower() in EXTS]
        for first, second in itertools.combinations(images, 2):
            emb_a, emb_b = embed(first), embed(second)
            if emb_a is None or emb_b is None:
                continue
            distance = float(face_recognition.face_distance([emb_a], emb_b)[0])
            samples.append((distance, folder == "known", group.name))
    return samples


def main():
    same = collect("known")
    diff = collect("unknown")
    all_samples = same + diff

    if not all_samples:
        print("experiments/known 与 experiments/unknown 里还没有可用的比对对。")
        print("请按目录结构放入图片后重跑，例如：")
        print("  experiments/known/P001/1.jpg, experiments/known/P001/2.jpg")
        print("  experiments/unknown/P001_vs_P002/a.jpg, .../b.jpg")
        return

    print(f"同人比对 {len(same)} 组，异人比对 {len(diff)} 组\n")

    for label, group in (("同人", same), ("异人", diff)):
        if not group:
            continue
        distances = [item[0] for item in group]
        print(f"{label}距离：min {min(distances):.4f} / "
              f"avg {sum(distances) / len(distances):.4f} / max {max(distances):.4f}")
    print()

    print("阈值扫描（判为同人的条件：距离 ≤ 阈值）")
    print("阈值    同人通过率   异人误判率   准确率")
    best = None
    for step in range(30, 61):
        threshold = step / 100
        true_accept = (
            sum(1 for d, _, _ in same if d <= threshold) / len(same) if same else 0
        )
        false_accept = (
            sum(1 for d, _, _ in diff if d <= threshold) / len(diff) if diff else 0
        )
        correct = sum(
            1 for d, is_same, _ in all_samples
            if (d <= threshold) == is_same
        )
        accuracy = correct / len(all_samples)
        print(f"{threshold:.2f}    {true_accept * 100:6.1f}%      "
              f"{false_accept * 100:6.1f}%      {accuracy * 100:6.1f}%")
        if best is None or accuracy > best[1]:
            best = (threshold, accuracy)

    print(f"\n准确率最高：阈值 {best[0]:.2f}，准确率 {best[1] * 100:.1f}%")
    print("把该值写入 settings 的 FACE_MATCH_THRESHOLD 即可生效"
          "（或设置同名环境变量）。")


if __name__ == "__main__":
    main()