# utils.py
import requests
from authentication_audit.models import AuthAuditLog

def get_client_ip(request):
    """Extrait la véritable IP de l'utilisateur via les en-têtes Nginx/Proxy."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '127.0.0.1')


def get_ip_info(ip):
    """Interroge ip-api.com pour obtenir le pays et la ville de l'IP."""
    # Évite l'appel API externe pour les adresses locales / développement
    if not ip or ip in ('127.0.0.1', 'localhost') or ip.startswith(('10.', '172.', '192.168.')):
        return {"country": "Réseau Local", "city": "Développement"}

    try:
        # Timeout court (2s) pour ne jamais bloquer la réponse de connexion
        response = requests.get(f"http://ip-api.com/json/{ip}", timeout=2)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "success":
                return {
                    "country": data.get("country", "Inconnu"),
                    "city": data.get("city", "Inconnu"),
                }
    except Exception:
        pass  # Fallback silencieux en cas de panne réseau/API

    return {"country": "Inconnu", "city": "Inconnu"}


def log_auth_event(request, event_type, username=None, user=None, risk_level="LOW", success=False):
    """
    Fonction centralisée pour enregistrer un événement d'audit d'authentification.
    Accorde automatiquement la géolocalisation et l'adresse IP.
    """
    ip = get_client_ip(request)
    geo = get_ip_info(ip)
    user_agent = request.META.get('HTTP_USER_AGENT', '')

    return AuthAuditLog.objects.create(
        user=user,
        username_attempt=username or (user.username if user else None),
        event_type=event_type,
        ip_address=ip,
        user_agent=user_agent,
        country=geo.get("country"),
        city=geo.get("city"),
        risk_level=risk_level,
        success=success
    )