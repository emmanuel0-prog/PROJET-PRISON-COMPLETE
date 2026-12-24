import base64
import random
import logging
from io import BytesIO

import pyotp
import qrcode

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.timezone import now

from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

# Importations locales
from authentication_audit.models import AuthAuditLog
from .models import Permission, RolePermission
from .permissions import HasDynamicPermission
from .serializers import PermissionSerializer, RolePermissionSerializer, UserSerializer
from .security import (
    is_ip_blocked,
    register_failed_attempt,
    reset_attempts,
    get_risk_level_from_attempts
)
from .utils import get_client_ip, log_auth_event

User = get_user_model()
logger = logging.getLogger(__name__)


def _is_user_administrator(user):
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or getattr(user, "role", "") == "ADMIN")
    )


# =========================================================
# 👤 USER MANAGEMENT (VIEWSET & CRUD)
# =========================================================

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, HasDynamicPermission]
    permission_code = 'manage_users'

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_user(request):
    if not _is_user_administrator(request.user):
        return Response({"error": "Accès réservé à l'administration nationale."}, status=403)

    try:
        from core.models import AffectationUtilisateur, Prison

        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')
        role = str(request.data.get('role', 'AGENT')).upper()
        establishment_id = request.data.get('etablissement_id')

        if not username or not email:
            return Response({"error": "Le nom d'utilisateur et l'email sont obligatoires."}, status=status.HTTP_400_BAD_REQUEST)
        if role not in dict(User.ROLE_CHOICES):
            return Response({"error": "Le rôle sélectionné est invalide."}, status=status.HTTP_400_BAD_REQUEST)

        national_roles = {"ADMIN", "MINISTRE", "INSPECTEUR"}
        if role not in national_roles and not establishment_id:
            return Response(
                {"error": "Un établissement est obligatoire pour ce profil."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        establishment = None
        if establishment_id:
            establishment = Prison.objects.filter(pk=establishment_id).first()
            if establishment is None:
                return Response(
                    {"error": "L'établissement sélectionné n'existe pas."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if User.objects.filter(username=username).exists():
            return Response({"error": "Cet utilisateur existe déjà."}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(email=email).exists():
            return Response({"error": "Cet email est déjà utilisé."}, status=status.HTTP_400_BAD_REQUEST)

        # Si aucun mot de passe n'est fourni, on en génère un temporaire
        if not password:
            import secrets
            password = secrets.token_urlsafe(10)

        # Instanciation directe pour éviter les erreurs de manager personnalisé
        user = User(
            username=username,
            email=email,
            role=role
        )
        user.set_password(password)
        user.save()
        if establishment is not None:
            AffectationUtilisateur.objects.create(
                utilisateur=user,
                etablissement=establishment,
            )

        # ✉️ ENVOI DE L'EMAIL DE BIENVENUE (Sécurisé)
        try:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            frontend_url = getattr(settings, 'FRONTEND_URL', 'https://167.71.2.177.sslip.io')
            reset_link = f"{frontend_url}/reset-password/{uid}/{token}/"

            send_mail(
                subject="Création de votre compte - Ministère de la Justice RDC",
                message=f"Bonjour {user.username},\n\nVotre compte a été créé avec succès.\nVeuillez configurer votre mot de passe via ce lien : {reset_link}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
        except Exception:
            pass

        return Response(
            {"message": "Utilisateur créé avec succès !", "id": str(user.pk)},
            status=status.HTTP_201_CREATED,
        )

    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        logger.error(f"Erreur critique dans create_user : {error_details}")
        return Response({
            "error": "Erreur interne du serveur",
            "details": str(e),
            "traceback": error_details
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_users(request):
    if not _is_user_administrator(request.user):
        return Response({"error": "Accès réservé à l'administration nationale."}, status=403)

    users = User.objects.select_related(
        "affectation_penitentiaire__etablissement"
    ).order_by("username")
    return Response([
        {
            "id": str(user.pk),
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "telephone": user.telephone,
            "is_active": user.is_active,
            "is_verified": user.is_verified,
            "two_factor_enabled": user.two_factor_enabled,
            "etablissement_id": getattr(
                getattr(user, "affectation_penitentiaire", None),
                "etablissement_id",
                None,
            ),
            "etablissement_nom": getattr(
                getattr(
                    getattr(user, "affectation_penitentiaire", None),
                    "etablissement",
                    None,
                ),
                "nom",
                None,
            ),
        }
        for user in users
    ])


@api_view(['PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def user_detail(request, pk):
    if not _is_user_administrator(request.user):
        return Response({"error": "Accès réservé à l'administration nationale."}, status=403)

    try:
        from core.models import AffectationUtilisateur, Prison

        user = User.objects.get(pk=pk)
    except User.DoesNotExist:
        return Response({"error": "Utilisateur non trouvé"}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'PATCH':
        new_role = request.data.get('role')
        if new_role:
            new_role = str(new_role).upper()
            if new_role not in dict(User.ROLE_CHOICES):
                return Response({"error": "Le rôle sélectionné est invalide."}, status=400)
            user.role = new_role

        for field in ("is_active", "is_verified", "telephone"):
            if field in request.data:
                setattr(user, field, request.data[field])
        if request.data.get("password"):
            user.set_password(request.data["password"])

        establishment_id = request.data.get("etablissement_id")
        national_roles = {"ADMIN", "MINISTRE", "INSPECTEUR"}
        if establishment_id:
            establishment = Prison.objects.filter(pk=establishment_id).first()
            if establishment is None:
                return Response({"error": "L'établissement sélectionné n'existe pas."}, status=400)
            AffectationUtilisateur.objects.update_or_create(
                utilisateur=user,
                defaults={"etablissement": establishment},
            )
        elif "etablissement_id" in request.data:
            if user.role not in national_roles:
                return Response(
                    {"error": "Un établissement est obligatoire pour ce profil."},
                    status=400,
                )
            AffectationUtilisateur.objects.filter(utilisateur=user).delete()
        elif user.role not in national_roles and not hasattr(user, "affectation_penitentiaire"):
            return Response(
                {"error": "Attribuez un établissement à ce profil local."},
                status=400,
            )

        user.save()
        return Response({"message": "Profil mis à jour"})

    elif request.method == 'DELETE':
        user.delete()
        return Response({"message": "Utilisateur supprimé"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_establishments_for_assignment(request):
    if not _is_user_administrator(request.user):
        return Response({"error": "Accès réservé à l'administration nationale."}, status=403)

    from core.models import Prison

    establishments = Prison.objects.order_by("nom").values("id", "nom", "code")
    return Response(list(establishments))


# =========================================================
# 🔐 AUTHENTIFICATION UNIFIÉE & SECURE (LOGIN & 2FA)
# =========================================================

@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    username = (request.data.get("username") or "").strip()
    password = request.data.get("password") or ""
    otp_code = request.data.get("otp")

    ip = get_client_ip(request)

    # 1. 🚫 Vérification du blocage IP
    if is_ip_blocked(ip):
        log_auth_event(
            request=request,
            event_type="ACCOUNT_LOCKED",
            username=username,
            risk_level="HIGH",
            success=False
        )
        return Response({"error": "IP bloquée suite à de trop nombreuses tentatives."}, status=status.HTTP_403_FORBIDDEN)

    # 2. 🔐 Authentification identifiant/mot de passe
    user = authenticate(username=username, password=password)

    if not user:
        attempts = register_failed_attempt(ip)
        risk = get_risk_level_from_attempts(attempts)

        log_auth_event(
            request=request,
            event_type="LOGIN_FAILED",
            username=username,
            risk_level=risk,
            success=False
        )
        return Response({"error": f"Identifiants invalides ({attempts}/5)"}, status=status.HTTP_401_UNAUTHORIZED)

    reset_attempts(ip)

    if not user.is_active:
        return Response({"error": "Compte désactivé"}, status=status.HTTP_403_FORBIDDEN)

    # 3. 🌍 Détection de connexion suspecte (Nouvelle IP)
    if user.last_login_ip and user.last_login_ip != ip:
        log_auth_event(
            request=request,
            event_type="SUSPICIOUS_LOGIN",
            user=user,
            risk_level="MEDIUM",
            success=True
        )

    # 4. 🔐 Verification 2FA (Double Facteur par Email & App)
    if user.two_factor_enabled:
        
        # --- A. SI AUCUN CODE N'EST FOURNI : ON ENVOIE L'EMAIL ---
        if not otp_code:
            email_otp = str(random.randint(100000, 999999))
            cache.set(f"email_otp_{user.id}", email_otp, timeout=300)

            try:
                send_mail(
                    "Votre code de sécurité 2FA",
                    f"Bonjour {user.username},\n\nVotre code de connexion sécurisé est : {email_otp}\n\nCe code expirera dans 5 minutes.",
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=True
                )
            except Exception as e:
                logger.error(f"Erreur d'envoi OTP par email pour {user.username}: {e}")

            log_auth_event(
                request=request,
                event_type="OTP_REQUIRED",
                user=user,
                risk_level="LOW",
                success=False
            )
            return Response({"step": "2FA_REQUIRED", "message": "Un code vous a été envoyé par email."}, status=status.HTTP_200_OK)

        # --- B. SI UN CODE EST FOURNI : ON LE VERIFIE ---
        clean_otp = str(otp_code).strip()

        cached_otp = cache.get(f"email_otp_{user.id}")
        is_email_valid = (cached_otp == clean_otp)

        is_app_valid = False
        if user.otp_secret:
            try:
                totp = pyotp.TOTP(user.otp_secret)
                is_app_valid = totp.verify(clean_otp, valid_window=1)
            except Exception:
                pass

        if not is_email_valid and not is_app_valid:
            log_auth_event(
                request=request,
                event_type="OTP_FAILED",
                user=user,
                risk_level="MEDIUM",
                success=False
            )
            return Response({"error": "Code OTP invalide ou expiré"}, status=status.HTTP_403_FORBIDDEN)

        if is_email_valid:
            cache.delete(f"email_otp_{user.id}")

        log_auth_event(
            request=request,
            event_type="OTP_SUCCESS",
            user=user,
            risk_level="LOW",
            success=True
        )

    # 5. 🎫 Mise à jour de l'utilisateur & Génération JWT
    user.last_login_ip = ip
    user.last_login = now()
    user.save(update_fields=["last_login_ip", "last_login"])

    log_auth_event(
        request=request,
        event_type="LOGIN_SUCCESS",
        user=user,
        risk_level="LOW",
        success=True
    )

    refresh = RefreshToken.for_user(user)
    permissions = list(
        RolePermission.objects.filter(role=user.role).values_list('permission__code', flat=True)
    )
    from core.models import AffectationUtilisateur

    assignment = (
        AffectationUtilisateur.objects.select_related("etablissement")
        .filter(utilisateur=user)
        .first()
    )

    return Response({
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "user": {
            "id": str(user.id),
            "username": user.username,
            "role": user.role,
            "permissions": permissions,
            "two_factor_enabled": user.two_factor_enabled,
            "is_superuser": user.is_superuser,
            "etablissement": (
                {
                    "id": assignment.etablissement_id,
                    "nom": assignment.etablissement.nom,
                }
                if assignment
                else None
            ),
        }
    })


# =========================================================
# 📱 GESTION 2FA (ACTIVATION & VERIFICATION)
# =========================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def enable_2fa(request):
    user = request.user

    secret = pyotp.random_base32()
    user.otp_secret = secret
    user.two_factor_enabled = False
    user.save(update_fields=['otp_secret', 'two_factor_enabled'])

    otp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
        name=user.username,
        issuer_name="RDC Prison System"
    )

    qr = qrcode.make(otp_uri)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()

    return Response({
        "secret": secret,
        "otp_uri": otp_uri,
        "qr_code": f"data:image/png;base64,{qr_base64}"
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def verify_2fa(request):
    user = request.user
    code = str(request.data.get("otp") or "").strip()

    if not user.otp_secret:
        return Response({"error": "2FA non initialisé"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        totp = pyotp.TOTP(user.otp_secret)

        if totp.verify(code, valid_window=1):
            user.two_factor_enabled = True
            user.save(update_fields=['two_factor_enabled'])

            log_auth_event(
                request=request,
                event_type="OTP_SUCCESS",
                user=user,
                risk_level="LOW",
                success=True
            )
            return Response({"message": "2FA activé avec succès"})
    except Exception as e:
        logger.error(f"Erreur validation activation 2FA: {e}")

    return Response({"error": "Code invalide ou expiré"}, status=status.HTTP_400_BAD_REQUEST)


# =========================================================
# 🗺️ CARTOGRAPHIE & TESTS AUDIT
# =========================================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def login_map(request):
    logs = AuthAuditLog.objects.filter(success=True).values(
        "ip_address", "country", "city", "timestamp"
    )
    return Response(list(logs))


class TestAuthView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        permissions = list(
            RolePermission.objects.filter(role=request.user.role).values_list('permission__code', flat=True)
        )
        return Response({
            "message": "Authentification réussie",
            "user": request.user.username,
            "role": request.user.role,
            "permissions": permissions
        })


# =========================================================
# 🛡️ GESTION DES PERMISSIONS & RÔLES
# =========================================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_permissions(request):
    perms = Permission.objects.all().order_by('category', 'name')
    serializer = PermissionSerializer(perms, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_role_permissions(request, role):
    role_perms = RolePermission.objects.filter(role=role)
    serializer = RolePermissionSerializer(role_perms, many=True)
    return Response(serializer.data)


class AssignPermissionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        role = request.data.get("role")
        permission_code = request.data.get("permission_code")

        if not role or not permission_code:
            return Response(
                {"error": "role et permission_code requis"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            permission = Permission.objects.get(code=permission_code)
            obj, created = RolePermission.objects.get_or_create(
                role=role,
                permission=permission
            )
            return Response({"message": "Ajoutée" if created else "Déjà existante"})
        except Permission.DoesNotExist:
            return Response(
                {"error": "Permission introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def remove_permission(request):
    role = request.data.get("role")
    permission_code = request.data.get("permission_code")

    if not role or not permission_code:
        return Response(
            {"error": "role et permission_code requis"},
            status=status.HTTP_400_BAD_REQUEST
        )

    deleted, _ = RolePermission.objects.filter(
        role=role,
        permission__code=permission_code
    ).delete()

    return Response({"message": "Supprimée" if deleted else "Aucune correspondance"})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_permissions(request):
    permissions = list(
        RolePermission.objects.filter(role=request.user.role).values_list('permission__code', flat=True)
    )
    return Response(permissions)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def all_roles_permissions(request):
    data = {}
    roles = [choice[0] for choice in RolePermission._meta.get_field('role').choices]

    for role in roles:
        perms = RolePermission.objects.filter(role=role).values_list('permission__code', flat=True)
        data[role] = list(perms)

    return Response(data)


# =========================================================
# 🚪 LOGOUT VIEW
# =========================================================

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get("refresh")
            if refresh_token:
                try:
                    token = RefreshToken(refresh_token)
                    token.blacklist()
                except Exception:
                    pass

            ip_address = request.META.get('REMOTE_ADDR')
            user_agent = request.META.get('HTTP_USER_AGENT', '')

            AuthAuditLog.objects.create(
                user=request.user,
                username_attempt=getattr(request.user, 'username', None),
                event_type="LOGOUT",
                ip_address=ip_address,
                user_agent=user_agent,
                success=True,
                risk_level="LOW"
            )

            return Response({"message": "Déconnexion réussie"}, status=status.HTTP_205_RESET_CONTENT)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# =========================================================
# 🔑 PASSWORD RESET & SET NEW PASSWORD
# =========================================================

@api_view(['POST'])
@permission_classes([AllowAny])
def set_new_password(request):
    uidb64 = request.data.get('uid')
    token = request.data.get('token')
    new_password = request.data.get('password')

    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.set_password(new_password)
        user.save()
        return Response({"message": "Mot de passe configuré avec succès ! Vous pouvez vous connecter."})
    else:
        return Response({"error": "Le lien est invalide ou a expiré."}, status=status.HTTP_400_BAD_REQUEST)


class PasswordResetRequestView(APIView):
    """
    Étape 1 : Demande de réinitialisation et envoi de l'OTP par e-mail
    """
    permission_classes = [AllowAny]

    def post(self, request):
        identifier = request.data.get('identifier')

        if not isinstance(identifier, str) or not identifier.strip():
            return Response(
                {"error": "L'identifiant ou l'adresse email est requis."},
                status=status.HTTP_400_BAD_REQUEST
            )

        identifier = identifier.strip()
        if (
            settings.EMAIL_BACKEND == 'django.core.mail.backends.smtp.EmailBackend'
            and not settings.EMAIL_HOST
        ):
            return Response(
                {"error": "La récupération par e-mail n'est pas configurée. Contactez l'administrateur."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        user = User.objects.filter(username=identifier).first() or \
               User.objects.filter(email=identifier).first()

        if user and user.email:
            otp = f"{random.randint(100000, 999999)}"
            cache_key = f"pwd_reset_{user.id}"

            try:
                sent_count = send_mail(
                    subject="Code de réinitialisation - Ministère de la Justice (RDC)",
                    message=(
                        f"Bonjour {user.username},\n\n"
                        f"Vous avez demandé la réinitialisation de votre mot de passe.\n"
                        f"Voici votre code de vérification à 6 chiffres :\n\n"
                        f"{otp}\n\n"
                        f"Ce code expire dans 10 minutes.\n"
                        f"Si vous n'êtes pas à l'origine de cette demande, veuillez ignorer cet e-mail."
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except Exception:
                cache.delete(cache_key)
                logging.getLogger(__name__).exception(
                    "Password reset email delivery failed."
                )
            else:
                if sent_count:
                    cache.set(cache_key, otp, timeout=600)
                else:
                    cache.delete(cache_key)
                    logging.getLogger(__name__).error(
                        "Password reset email backend did not send a message."
                    )

        return Response(
            {
                "message": (
                    "Si ce compte est associé à cette adresse, un code a été envoyé. "
                    "Vérifiez votre boîte de réception et vos courriers indésirables."
                )
            },
            status=status.HTTP_200_OK
        )


class PasswordResetConfirmView(APIView):
    """
    Étape 2 : Vérification de l'OTP et mise à jour du mot de passe
    """
    permission_classes = [AllowAny]

    def post(self, request):
        identifier = request.data.get('identifier')
        otp = request.data.get('otp')
        new_password = request.data.get('new_password')

        if not all([identifier, otp, new_password]):
            return Response(
                {"error": "Identifiant, OTP et nouveau mot de passe sont requis."},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = User.objects.filter(username=identifier).first() or \
               User.objects.filter(email=identifier).first()

        if not user:
            return Response(
                {"error": "Action impossible. Identifiant invalide."},
                status=status.HTTP_400_BAD_REQUEST
            )

        cache_key = f"pwd_reset_{user.id}"
        cached_otp = cache.get(cache_key)

        if cached_otp and str(cached_otp) == str(otp):
            user.set_password(new_password)
            user.save()
            cache.delete(cache_key)

            return Response(
                {"message": "Mot de passe réinitialisé avec succès."},
                status=status.HTTP_200_OK
            )
        else:
            return Response(
                {"error": "Code OTP invalide ou expiré."},
                status=status.HTTP_400_BAD_REQUEST
            )



from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from .models import MenuSection, MenuItem, RolePermission
from .serializers import MenuSectionAdminSerializer, MenuItemAdminSerializer


# --- VUE POUR L'AFFICHAGE DU MENU UTILISATEUR (EXISTANTE) ---
class UserMenuView(APIView):
    permission_classes = [IsAuthenticated]

    ROLE_MENU_PATHS = {
        "MINISTRE": ("/dashministre", "/dashia", "/rapport-ia-ministre", "/geographie", "/prisons"),
        "INSPECTEUR": (
            "/audit-logs", "/auth-audit", "/rapport-ia-ministre", "/geographie",
            "/prisons", "/detenus/liste", "/documents-ecrou",
        ),
        "DIRECTEUR": (
            "/team", "/contacts", "/invoices", "/form", "/calendar", "/bar", "/pie",
            "/stream", "/line", "/faq", "/geography", "/geographie", "/biometrie",
            "/dossiers", "/personnel", "/visiteurs", "/carcerale", "/detenus",
            "/corbeille", "/intelligence", "/prisons", "/tribunaux", "/parquets",
            "/documents-ecrou", "/pavillons", "/cellules", "/managaffectations",
            "/mouvements-exterieurs-manage", "/centres-operations", "/stocks",
            "/preci", "/validation-deces", "/manage-deces", "/dashboard-medecin",
        ),
        "GREFFIER": (
            "/detenus/liste",
            "/detenus/juridique",
            "/detenus/identification",
            "/detenus/alertes",
            "/detenus/vigie",
            "/dossiers",
            "/documents-ecrou",
            "/tribunaux",
            "/parquets",
        ),
        "MEDECIN": ("/carcerale/medical", "/dashboard-medecin", "/deces", "/manage-deces"),
        "INTENDANT": ("/stocks", "/carcerale/cantine", "/preci", "/centres-operations"),
        "AGENT": ("/personnel/presence", "/personnel/kiosque", "/carcerale", "/detenus/liste", "/detenus/identification"),
        "SECURITE": (
            "/carcerale/controle", "/carcerale/mouvement", "/intelligence",
            "/centres-operations", "/mouvements-exterieurs-manage", "/visiteurs",
            "/detenus/liste", "/detenus/identification",
        ),
    }

    @classmethod
    def role_can_access_path(cls, role, path):
        if role == "ADMIN":
            return True
        normalized_path = f"/{path.strip('/')}"
        if normalized_path == "/":
            return True
        return any(
            normalized_path == allowed_path or normalized_path.startswith(f"{allowed_path}/")
            for allowed_path in cls.ROLE_MENU_PATHS.get(role, ())
        )

    def get(self, request):
        user = request.user
        user_role = user.role
        is_superuser = user.is_superuser

        if is_superuser or user_role == "ADMIN":
            sections = MenuSection.objects.filter(is_active=True).prefetch_related('items')
            menu_structure = []
            for section in sections:
                items = section.items.filter(is_active=True).order_by('order')
                if items.exists():
                    menu_structure.append({
                        "title": section.title,
                        "items": [{"title": i.title, "path": i.path, "icon": i.icon} for i in items]
                    })
            return Response(menu_structure)

        user_permission_ids = RolePermission.objects.filter(role=user_role).values_list('permission_id', flat=True)

        sections = MenuSection.objects.filter(is_active=True).order_by('order')
        menu_structure = []

        for section in sections:
            items = section.items.filter(is_active=True).filter(
                Q(allowed_roles__role=user_role) |
                Q(required_permission_id__in=user_permission_ids) |
                Q(allowed_roles__isnull=True, required_permission__isnull=True)
            ).distinct().order_by('order')

            visible_items = [
                item for item in items
                if self.role_can_access_path(user_role, item.path)
            ]
            if visible_items:
                menu_structure.append({
                    "title": section.title,
                    "items": [
                        {
                            "title": item.title,
                            "path": item.path,
                            "icon": item.icon
                        }
                        for item in visible_items
                    ]
                })

        return Response(menu_structure)


# --- VUES ADMIN D'ÉDITION POUR MENU MANAGER ---
class MenuManagementView(APIView):
    """Renvoie TOUTES les sections et sous-menus (actifs ou inactifs) avec les rôles associés."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sections = MenuSection.objects.prefetch_related('items__allowed_roles').all().order_by('order')
        serializer = MenuSectionAdminSerializer(sections, many=True)
        return Response(serializer.data)


class MenuSectionViewSet(ModelViewSet):
    """CRUD complet pour les Sections du Menu."""
    queryset = MenuSection.objects.all().order_by('order')
    serializer_class = MenuSectionAdminSerializer
    permission_classes = [IsAuthenticated]


class MenuItemViewSet(ModelViewSet):
    """CRUD complet pour les Éléments/Sous-menus."""
    queryset = MenuItem.objects.all().order_by('order')
    serializer_class = MenuItemAdminSerializer
    permission_classes = [IsAuthenticated]