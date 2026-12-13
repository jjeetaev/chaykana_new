import random
from django.conf import settings

_memory_codes = {}

try:
    import redis
    _r = redis.Redis(
        host=getattr(settings, "REDIS_HOST", "localhost"),
        port=getattr(settings, "REDIS_PORT", 6379),
        db=getattr(settings, "REDIS_DB", 0),
        password=getattr(settings, "REDIS_PASSWORD", None),
        decode_responses=True,
    )
except Exception:
    _r = None


def generate_confirmation_code():
    return f"{random.randint(0, 999999):06d}"


def save_confirmation_code(email, code):
    if _r is not None:
        try:
            _r.setex(email, 300, code)
            return
        except Exception:
            pass
    _memory_codes[email] = code


def validate_confirmation_code(email, code):
    if _r is not None:
        try:
            stored_code = _r.get(email)
            if stored_code is None or stored_code != code:
                return False
            _r.delete(email)
            return True
        except Exception:
            pass
    stored = _memory_codes.get(email)
    if stored is None or stored != code:
        return False
    del _memory_codes[email]
    return True
