from django.contrib import admin

from .models import Person, RecognizeRecord


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ("name", "employee_no", "created_at")
    search_fields = ("name", "employee_no")


@admin.register(RecognizeRecord)
class RecognizeRecordAdmin(admin.ModelAdmin):
    list_display = ("id", "result", "matched_name", "distance", "created_at")
    list_filter = ("result",)
