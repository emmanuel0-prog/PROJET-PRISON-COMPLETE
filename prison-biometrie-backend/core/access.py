from django.core.exceptions import FieldDoesNotExist
from rest_framework.exceptions import PermissionDenied, ValidationError


NATIONAL_ESTABLISHMENT_ROLES = {"INSPECTEUR"}
NATIONAL_READ_ROLES = {"ADMIN", "INSPECTEUR", "MINISTRE"}


def accessible_establishment_ids(user):
    if not user or not user.is_authenticated:
        return ()
    if user.is_superuser or getattr(user, "role", "") in NATIONAL_ESTABLISHMENT_ROLES:
        return None

    from .models import AffectationUtilisateur

    return tuple(
        AffectationUtilisateur.objects.filter(utilisateur=user)
        .values_list("etablissement_id", flat=True)
    )


def resolve_write_establishment_id(user, requested_id=None):
    establishment_ids = accessible_establishment_ids(user)
    if establishment_ids is None:
        if not requested_id:
            raise ValidationError({
                "prison": "Un établissement doit être sélectionné."
            })
        from .models import Prison

        if not Prison.objects.filter(pk=requested_id).exists():
            raise ValidationError({"prison": "Établissement introuvable."})
        return requested_id

    if not establishment_ids:
        raise PermissionDenied("Aucun établissement n'est affecté à ce compte.")
    if requested_id is None:
        if len(establishment_ids) != 1:
            raise ValidationError({
                "prison": "Sélectionnez un établissement autorisé."
            })
        return establishment_ids[0]
    if str(requested_id) not in {str(value) for value in establishment_ids}:
        raise PermissionDenied("Cette opération concerne un autre établissement.")
    return requested_id


def scope_queryset(queryset, user, lookup, national_roles=None):
    if not lookup:
        return queryset

    national_roles = national_roles or NATIONAL_ESTABLISHMENT_ROLES
    if (
        user
        and user.is_authenticated
        and (
            user.is_superuser
            or getattr(user, "role", "") in national_roles
        )
    ):
        return queryset

    establishment_ids = accessible_establishment_ids(user)
    if not establishment_ids:
        return queryset.none()
    return queryset.filter(**{f"{lookup}__in": establishment_ids})


def _object_establishment_id(instance):
    if not hasattr(instance, "_meta"):
        return None
    if instance._meta.model_name == "prison":
        return instance.pk

    direct_id = getattr(instance, "prison_id", None)
    if direct_id is not None:
        return direct_id

    relation_paths = (
        ("detenu", "prison_id"),
        ("detenu_visite", "prison_id"),
        ("agent", "prison_id"),
        ("pavillon", "prison_id"),
        ("cellule", "pavillon", "prison_id"),
        ("article", "prison_id"),
        ("mouvement", "detenu", "prison_id"),
        ("affectation", "detenu", "prison_id"),
        ("document", "detenu", "prison_id"),
    )
    for path in relation_paths:
        value = instance
        for attribute in path:
            value = getattr(value, attribute, None)
            if value is None:
                break
        if value is not None:
            return value
    return None


def assert_establishment_access(user, values):
    establishment_ids = accessible_establishment_ids(user)
    if establishment_ids is None:
        return
    if not establishment_ids:
        raise PermissionDenied("Aucun établissement n'est affecté à ce compte.")

    def check(value):
        if isinstance(value, dict):
            for nested in value.values():
                check(nested)
            return
        if isinstance(value, (list, tuple, set)):
            for nested in value:
                check(nested)
            return

        establishment_id = _object_establishment_id(value)
        if establishment_id is not None and establishment_id not in establishment_ids:
            raise PermissionDenied(
                "Cette opération concerne un autre établissement."
            )

    check(values)


class EstablishmentScopeMixin:
    establishment_lookup = None
    national_scope_roles = NATIONAL_ESTABLISHMENT_ROLES

    def scope_establishment(self, queryset):
        return scope_queryset(
            queryset,
            self.request.user,
            self.establishment_lookup,
            self.national_scope_roles,
        )

    def get_queryset(self):
        return self.scope_establishment(super().get_queryset())

    def _validate_write_scope(self, serializer):
        user = self.request.user
        establishment_ids = accessible_establishment_ids(user)
        data = serializer.validated_data

        if establishment_ids is not None and not establishment_ids:
            raise PermissionDenied(
                "Aucun établissement n'est affecté à ce compte."
            )

        assert_establishment_access(user, data)
        defaults = {}
        model = serializer.Meta.model
        try:
            prison_field = model._meta.get_field("prison")
        except FieldDoesNotExist:
            prison_field = None

        if prison_field is not None and establishment_ids is not None:
            prison = data.get("prison")
            if prison is None:
                if len(establishment_ids) != 1:
                    raise ValidationError({
                        "prison": "Sélectionnez un établissement autorisé."
                    })
                defaults["prison_id"] = establishment_ids[0]
            elif prison.pk not in establishment_ids:
                raise PermissionDenied(
                    "Cette opération concerne un autre établissement."
                )
        elif prison_field is not None and data.get("prison") is None:
            raise ValidationError({
                "prison": "Un établissement doit être sélectionné."
            })

        return defaults

    def perform_create(self, serializer):
        defaults = self._validate_write_scope(serializer)
        serializer.save(**defaults)

    def perform_update(self, serializer):
        defaults = self._validate_write_scope(serializer)
        serializer.save(**defaults)
