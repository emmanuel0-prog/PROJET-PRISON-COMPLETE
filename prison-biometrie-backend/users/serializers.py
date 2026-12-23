from rest_framework import serializers
from .models import User, Permission, RolePermission, MenuSection, MenuItem, MenuItemRole

# =========================================================
# 🔹 USER SERIALIZER
# =========================================================
class UserSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'role',
            'telephone',
            'two_factor_enabled',
            'is_verified',
            'permissions'
        ]

    def get_permissions(self, obj):
        return list(
            RolePermission.objects.filter(role=obj.role)
            .values_list('permission__code', flat=True)
        )


# =========================================================
# 🔹 PERMISSION SERIALIZER
# =========================================================
class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ['id', 'name', 'code', 'category']


# =========================================================
# 🔹 ROLE PERMISSION SERIALIZER
# =========================================================
class RolePermissionSerializer(serializers.ModelSerializer):
    permission = PermissionSerializer()

    class Meta:
        model = RolePermission
        fields = ['id', 'role', 'permission']


# =========================================================
# 🔹 MENU ADMIN SERIALIZERS (POUR MENU MANAGER)
# =========================================================
class MenuItemAdminSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    section_id = serializers.PrimaryKeyRelatedField(
        queryset=MenuSection.objects.all(), source='section', write_only=True
    )

    class Meta:
        model = MenuItem
        fields = ['id', 'section', 'section_id', 'title', 'path', 'icon', 'order', 'is_active', 'roles']
        extra_kwargs = {'section': {'read_only': True}}

    def get_roles(self, obj):
        return list(obj.allowed_roles.values_list('role', flat=True))

    def create(self, validated_data):
        roles_data = self.context['request'].data.get('roles', [])
        menu_item = MenuItem.objects.create(**validated_data)
        for role in roles_data:
            MenuItemRole.objects.create(menu_item=menu_item, role=role)
        return menu_item

    def update(self, instance, validated_data):
        roles_data = self.context['request'].data.get('roles', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if roles_data is not None:
            instance.allowed_roles.all().delete()
            for role in roles_data:
                MenuItemRole.objects.create(menu_item=instance, role=role)
        return instance


class MenuSectionAdminSerializer(serializers.ModelSerializer):
    items = MenuItemAdminSerializer(many=True, read_only=True)

    class Meta:
        model = MenuSection
        fields = ['id', 'title', 'order', 'is_active', 'items']