from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class SafeCityUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("SafeCity", {"fields": ("role", "phone", "work_area")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("SafeCity", {"fields": ("role",)}),
    )
    list_display = ("username", "email", "role", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_superuser", "is_active")
