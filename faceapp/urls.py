from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    # 页面
    path("", views.index, name="index"),
    path("login/", views.login_view, name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("recognize/", views.recognize_page, name="recognize_page"),
    path("persons/", views.person_page, name="person_page"),
    path("records/", views.record_page, name="record_page"),
    path("dashboard/", views.dashboard_page, name="dashboard_page"),
    path("admins/", views.admin_page, name="admin_page"),
    path("departments/", views.department_page, name="department_page"),
    # 部门接口
    path("api/departments/", views.department_list, name="department_list"),
    path("api/departments/options/", views.department_options, name="department_options"),
    path("api/departments/create/", views.department_create, name="department_create"),
    path("api/departments/<int:pk>/update/", views.department_update, name="department_update"),
    path("api/departments/<int:pk>/delete/", views.department_delete, name="department_delete"),
    # 账号接口
    path("api/admins/", views.admin_list, name="admin_list"),
    path("api/admins/create/", views.admin_create, name="admin_create"),
    path("api/admins/<int:pk>/delete/", views.admin_delete, name="admin_delete"),
    # 人员接口
    path("api/persons/", views.person_list, name="person_list"),
    path("api/persons/create/", views.person_create, name="person_create"),
    path("api/persons/<int:pk>/update/", views.person_update, name="person_update"),
    path("api/persons/<int:pk>/delete/", views.person_delete, name="person_delete"),
    # 人脸接口
    path("api/persons/<int:pk>/faces/", views.person_faces, name="person_faces"),
    path("api/persons/<int:pk>/faces/add/", views.face_register, name="face_register"),
    path("api/faces/<int:pk>/delete/", views.face_delete, name="face_delete"),
    path("api/recognize/", views.recognize, name="recognize"),
    # 记录与统计
    path("api/records/", views.record_list, name="record_list"),
    path("api/records/export/", views.record_export, name="record_export"),
    path("api/dashboard/", views.dashboard_data, name="dashboard_data"),
]