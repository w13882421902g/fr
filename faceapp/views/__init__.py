from .account import admin_create, admin_delete, admin_list, admin_page
from .department import (
    department_create,
    department_delete,
    department_list,
    department_options,
    department_page,
    department_update,
)
from .face import face_delete, face_register, person_faces, recognize
from .pages import (
    dashboard_page,
    index,
    login_view,
    person_page,
    record_page,
    recognize_page,
)
from .person import person_create, person_delete, person_list, person_update
from .record import record_export, record_list
from .stats import dashboard_data

__all__ = [
    "login_view", "index",
    "recognize_page", "person_page", "record_page", "dashboard_page", "admin_page",
    "department_page",
    "person_list", "person_create", "person_update", "person_delete",
    "face_register", "face_delete", "person_faces", "recognize",
    "record_list", "record_export", "dashboard_data",
    "admin_list", "admin_create", "admin_delete",
    "department_list", "department_create", "department_update",
    "department_delete", "department_options",
]