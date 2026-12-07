"""fr 应用路由。"""
from django.urls import path

from . import views

app_name = "fr"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("enroll/", views.enroll_view, name="enroll"),
    path("recognize/", views.recognize_view, name="recognize"),
    path("api/recognize/", views.recognize_api, name="recognize_api"),
    path("records/", views.records_view, name="records"),
    path("result/<int:record_id>/", views.result_view, name="result"),
    path("admins/", views.admin_users_view, name="admin_users"),
    path("", views.recognize_view, name="home"),
]
