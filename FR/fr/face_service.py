"""人脸比对服务：封装 face_recognition，隔离算法依赖。

对外暴露：
- extract_encoding(image_bytes) -> encoding | None
- encode_to_str / decode_from_str  编码入库序列化
- compare(unknown_encoding, known_encoding) -> float 距离
- is_match(distance) -> bool
"""
import io
import json
import logging

from django.conf import settings

logger = logging.getLogger(__name__)

# 延迟导入：未安装 face_recognition 时工程仍可启动，真正比对时才报错
_fr = None


def _load():
    global _fr
    if _fr is None:
        import face_recognition  # noqa: WPS433
        _fr = face_recognition
    return _fr


def encode_to_str(encoding) -> str:
    """把 128 维编码序列化为字符串入库。"""
    return json.dumps([float(x) for x in encoding])


def decode_from_str(raw: str):
    """从入库字符串还原编码列表；空串或损坏时返回 None。"""
    if not raw:
        return None
    try:
        data = json.loads(raw)
        return [float(x) for x in data]
    except (ValueError, TypeError):
        return None


def extract_encoding(image_bytes: bytes):
    """从图片字节中提取第一张人脸的编码；未检测到人脸返回 None。"""
    fr = _load()
    image = fr.load_image_file(io.BytesIO(image_bytes))
    encodings = fr.face_encodings(image)
    if not encodings:
        return None
    return encodings[0]


def compare(unknown_encoding, known_encoding) -> float:
    """返回两组编码的欧氏距离，越小越相似。"""
    fr = _load()
    distance = fr.face_distance([known_encoding], unknown_encoding)[0]
    return float(distance)


def is_match(distance: float) -> bool:
    return distance <= settings.FACE_MATCH_THRESHOLD
