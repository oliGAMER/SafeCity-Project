from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Organization, User


@admin.register(User)
class SafeCityUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("SafeCity", {"fields": ("role", "phone", "work_area", "organization")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("SafeCity", {"fields": ("role",)}),
    )
    list_display = ("username", "email", "phone", "role", "organization", "is_staff", "is_active")
    list_filter = ("role", "is_staff", "is_superuser", "is_active")
    list_select_related = ("organization",)


class MemberInline(admin.TabularInline):
    """Lists an organization's volunteers on its admin page (read-only)."""

    model = User
    fields = ("username", "first_name", "last_name", "phone", "email")
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "verification_status", "contact_info")
    list_editable = ("verification_status",)  # verify straight from the list
    list_filter = ("verification_status",)
    search_fields = ("name", "contact_info")
    inlines = [MemberInline]
