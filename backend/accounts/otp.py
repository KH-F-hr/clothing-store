import secrets
import hmac

from django.conf import settings


def generate_otp():
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(phone_number, code):
    message = f"otp:v1:{phone_number}:{code}".encode("utf-8")
    key = settings.SECRET_KEY.encode("utf-8")

    return hmac.new(key, message, "sha256").hexdigest()


def verify_otp(phone_number, code, stored_hash):
    expected_hash = hash_otp(phone_number, code)

    return hmac.compare_digest(expected_hash, stored_hash)