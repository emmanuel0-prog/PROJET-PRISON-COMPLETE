import threading
from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_ipv46_address
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.exceptions import AuthenticationFailed

# Instance unique partagée pour stocker les métriques par thread de requête
_thread_locals = threading.local()

class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # 1. Détermination de l'adresse IP réelle (gère le local et les proxys de production)
        ip_client = self.get_client_ip(request)
        _thread_locals.ip = ip_client

        # 2. Capture de l'utilisateur (Compatibilité totale avec DRF JWT et sessions admin)
        user = getattr(request, 'user', None)

        if not user or not user.is_authenticated:
            # Si le middleware standard de Django n'a pas trouvé de session (cas de l'API React/Angular),
            # on force l'évaluation du token JWT manuellement.
            try:
                jwt_authenticator = JWTAuthentication()
                auth_res = jwt_authenticator.authenticate(request)
                if auth_res is not None:
                    user, token = auth_res
                    request.user = user # Met à jour la requête pour le reste du cycle
            except AuthenticationFailed:
                # Si le token est invalide, expiré ou absent, l'utilisateur reste anonyme
                user = None

        # 3. Stockage dans le Thread Local
        if user and user.is_authenticated:
            _thread_locals.user = user
        else:
            _thread_locals.user = None

        try:
            response = self.get_response(request)
        except Exception:
            self.record_api_request(request, status_code=500)
            raise
        else:
            self.record_api_request(request, status_code=response.status_code)
            return response
        finally:
            self.cleanup()

    def record_api_request(self, request, status_code):
        is_api = request.path.startswith("/api/")
        is_admin = request.path.startswith("/admin/")
        if (
            not (is_api or is_admin)
            or request.path.startswith("/admin/core/traceuraudit/")
            or getattr(request, "audit_logged", False)
        ):
            return

        from .models import TraceurAudit

        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            user = None

        path_parts = [part for part in request.path.strip("/").split("/") if part]
        resource = path_parts[1] if len(path_parts) > 1 else "api"
        action = self.get_action(request)
        user_model = apps.get_model(apps.get_app_config("users").label, "User")
        content_type = ContentType.objects.get_for_model(user_model)

        TraceurAudit.objects.create(
            content_type=content_type,
            object_id=str(getattr(user, "pk", None) or request.path),
            type_action=action,
            table_concernee=resource[:100],
            module=resource[:100],
            entite_cible=resource[:150],
            entite_id=path_parts[2] if len(path_parts) > 2 else "",
            utilisateur=user,
            role_utilisateur=getattr(user, "role", ""),
            matricule_agent=getattr(user, "matricule", ""),
            etablissement_penitentiaire_id=getattr(user, "prison_id", None),
            date_action=timezone.now(),
            adresse_ip=self.get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
            statut_succes_echec=200 <= status_code < 400,
        )

    @staticmethod
    def get_action(request):
        path = request.path.lower()
        if "login" in path:
            return "LOGIN"
        if "logout" in path:
            return "LOGOUT"
        if any(part in path for part in ("export", "download")) or (
            request.method == "POST" and "rapport" in path
        ):
            return "EXPORT"
        if "valider" in path or "validation" in path:
            return "VALIDATION"
        if "rejeter" in path or "rejet" in path:
            return "REJET"
        if request.method == "GET":
            return "READ_SENSITIVE"
        if request.method in ("PUT", "PATCH"):
            return "UPDATE"
        if request.method == "DELETE":
            return "DELETE"
        return "CREATE"

    def cleanup(self):
        if hasattr(_thread_locals, 'user'):
            del _thread_locals.user
        if hasattr(_thread_locals, 'ip'):
            del _thread_locals.ip

    def get_client_ip(self, request):
        ip_address = request.META.get('REMOTE_ADDR', '127.0.0.1')
        try:
            validate_ipv46_address(ip_address)
        except DjangoValidationError:
            return None
        return ip_address


# --- Fonctions utilitaires globales pour vos modèles et mixins ---
def get_current_user():
    user = getattr(_thread_locals, 'user', None)
    return user if user and user.is_authenticated else None

def get_current_ip():
    return getattr(_thread_locals, 'ip', '127.0.0.1')