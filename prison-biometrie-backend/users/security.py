# security.py
from django.core.cache import cache

MAX_ATTEMPTS = 5
BLOCK_TIME = 300  # 5 minutes de blocage (300 secondes)

def get_cache_key(ip):
    return f"login_attempts_{ip}"

def is_ip_blocked(ip):
    """Vérifie si l'IP a dépassé le quota de tentatives autorisées."""
    attempts = cache.get(get_cache_key(ip), 0)
    return attempts >= MAX_ATTEMPTS

def register_failed_attempt(ip):
    """Incremente le compteur d'échecs pour l'IP donnée."""
    key = get_cache_key(ip)
    attempts = cache.get(key, 0) + 1
    cache.set(key, attempts, timeout=BLOCK_TIME)
    return attempts

def reset_attempts(ip):
    """Réinitialise le compteur d'échecs après une connexion réussie."""
    cache.delete(get_cache_key(ip))

def get_risk_level_from_attempts(attempts):
    """Détermine le niveau de risque selon le nombre d'échecs accumulés."""
    if attempts >= MAX_ATTEMPTS:
        return "HIGH"
    elif attempts >= 3:
        return "MEDIUM"
    return "LOW"