"""数据模型：登记人员（库底照）与识别记录。"""
from django.db import models


class Person(models.Model):
    """已登记人员，一人一张库底人脸照片。"""
    name = models.CharField("姓名", max_length=64, unique=True)
    employee_no = models.CharField("工号/学号", max_length=64, unique=True)
    photo = models.ImageField("库底照片", upload_to="facedb/")
    # 128 维人脸编码（base64 字符串），注册时由后台提取并落库，比对时直接读取，避免重复读图
    encoding = models.TextField("人脸编码", blank=True, default="")
    created_at = models.DateTimeField("登记时间", auto_now_add=True)

    class Meta:
        verbose_name = "登记人员"
        verbose_name_plural = "登记人员"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name}({self.employee_no})"


class RecognizeRecord(models.Model):
    """一次人脸识别的记录：抓拍图 + 比对结果。"""
    RESULT_UNKNOWN = "unknown"
    RESULT_MATCH = "match"
    RESULT_NO_FACE = "no_face"
    RESULT_CHOICES = [
        (RESULT_MATCH, "识别成功"),
        (RESULT_UNKNOWN, "未匹配"),
        (RESULT_NO_FACE, "未检测到人脸"),
    ]

    person = models.ForeignKey(
        Person, verbose_name="命中人员", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="records",
    )
    result = models.CharField("结果", max_length=16, choices=RESULT_CHOICES)
    matched_name = models.CharField("命中姓名", max_length=64, blank=True, default="")
    distance = models.FloatField("相似度距离", null=True, blank=True)
    snapshot = models.ImageField("抓拍照片", upload_to="snapshots/", null=True, blank=True)
    message = models.CharField("结果说明", max_length=255, blank=True, default="")
    created_at = models.DateTimeField("识别时间", auto_now_add=True)

    class Meta:
        verbose_name = "识别记录"
        verbose_name_plural = "识别记录"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_result_display()} {self.matched_name or '-'} {self.created_at:%Y-%m-%d %H:%M}"
