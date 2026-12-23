from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    login_view,
    LogoutView,
    TestAuthView,
    get_permissions,
    get_role_permissions,
    AssignPermissionView,
    remove_permission,
    my_permissions,
    all_roles_permissions,
    list_users,
    list_establishments_for_assignment,
    user_detail,
    create_user,
    set_new_password,
    enable_2fa,
    verify_2fa,
    login_map,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    UserMenuView,           # Menu dynamique pour l'utilisateur connecté
    MenuManagementView,     # Menu complet pour l'administration (MenuManager.jsx)
    MenuSectionViewSet,     # CRUD API des sections de menu
    MenuItemViewSet,        # CRUD API des éléments/sous-menus
)

# 🤖 Router DRF pour la gestion CRUD automatique des Sections et Éléments de Menu
router = DefaultRouter()
router.register(r'admin/menu-sections', MenuSectionViewSet, basename='admin-menu-sections')
router.register(r'admin/menu-items', MenuItemViewSet, basename='admin-menu-items')

urlpatterns = [
    # 🔐 AUTHENTIFICATION & RÉCUPÉRATION
    path('login/', login_view, name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('test-auth/', TestAuthView.as_view(), name='test-auth'),
    path('set-password/', set_new_password, name='set-password'),
    path('password-reset/request/', PasswordResetRequestView.as_view(), name='password-reset-request'),
    path('password-reset/confirm/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),

    # 📱 2FA & AUDIT
    path('2fa/enable/', enable_2fa, name='enable-2fa'),
    path('2fa/verify/', verify_2fa, name='verify-2fa'),
    path('audit/map/', login_map, name='login-map'),

    # 👤 UTILISATEURS
    path('users/', list_users, name='list-users'),
    path('users/establishments/', list_establishments_for_assignment, name='user-establishments'),
    path('users/create/', create_user, name='create-user'),
    path('users/<uuid:pk>/', user_detail, name='user-detail'),

    # 🗺️ MENUS DYNAMIQUES & ADMINISTRATION
    path('menu/', UserMenuView.as_view(), name='user-menu'),
    path('admin/menu-management/', MenuManagementView.as_view(), name='admin-menu-management'),
    path('', include(router.urls)),  # Inclut /admin/menu-sections/ et /admin/menu-items/

    # 🛡️ PERMISSIONS (RBAC)
    path('users/permissions/', get_permissions, name='permissions-list'),
    path('users/permissions/assign/', AssignPermissionView.as_view(), name='assign-permission'),
    path('users/permissions/remove/', remove_permission, name='remove-permission'),
    path('users/permissions/me/', my_permissions, name='my-permissions'),
    path('users/permissions/all/', all_roles_permissions, name='all-roles-permissions'),
    path('users/permissions/<str:role>/', get_role_permissions, name='permissions-by-role'),
]