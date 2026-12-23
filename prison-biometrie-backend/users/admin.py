from django.contrib import admin
from .models import User, Permission, RolePermission, MenuSection, MenuItem, MenuItemRole

# =========================================================
# 1. GESTION DES UTILISATEURS
# =========================================================
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'role', 'is_staff', 'two_factor_enabled', 'is_verified')
    list_filter = ('role', 'two_factor_enabled', 'is_verified', 'is_staff')
    search_fields = ('username', 'email', 'telephone')


# =========================================================
# 2. GESTION DES PERMISSIONS ET RÔLES
# =========================================================
@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'category')
    search_fields = ('name', 'code', 'category')
    list_filter = ('category',)


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ('role', 'permission')
    list_filter = ('role', 'permission__category')
    search_fields = ('role', 'permission__name', 'permission__code')


# =========================================================
# 3. GESTION DES MENUS DYNAMIQUES
# =========================================================
class MenuItemRoleInline(admin.TabularInline):
    model = MenuItemRole
    extra = 1


class MenuItemInline(admin.TabularInline):
    model = MenuItem
    extra = 1


@admin.register(MenuSection)
class MenuSectionAdmin(admin.ModelAdmin):
    list_display = ('title', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    inlines = [MenuItemInline]


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'section', 'path', 'icon', 'required_permission', 'order', 'is_active')
    list_filter = ('section', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('title', 'path', 'icon')
    inlines = [MenuItemRoleInline]