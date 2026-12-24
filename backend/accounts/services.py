import re
from datetime import timedelta
from django.db.models import F
from django.db import transaction
from django.utils import timezone

from .models import OTPCode
from .otp import generate_otp, hash_otp, verify_otp
from .utils import normalize_phone_number
import secrets
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password

def create_otp(phone):
    phone = normalize_phone_number(phone)
    now = timezone.now()

    with transaction.atomic():
        last_otp = OTPCode.objects.filter(
            phone_number=phone
        ).order_by("-created_at").first()

        if last_otp and now - last_otp.created_at < timedelta(seconds=60):
            raise ValueError("Please wait before requesting another code")

        code = generate_otp()

        OTPCode.objects.filter(
            phone_number=phone,
            is_used=False
        ).update(is_used=True)

        OTPCode.objects.create(
            phone_number=phone,
            code_hash=hash_otp(phone, code),
            expires_at=now + timedelta(minutes=2)
        )

    return code
def validate_otp(phone, code):
    phone = normalize_phone_number(phone)

    if not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code):
        return False

    with transaction.atomic():
        otp = OTPCode.objects.select_for_update().filter(
            phone_number=phone,
            is_used=False
        ).order_by("-created_at").first()

        if otp is None:
            return False

        if timezone.now() >= otp.expires_at:
            return False

        if otp.attempts >= 5:
            return False

        if not verify_otp(phone, code, otp.code_hash):
            OTPCode.objects.filter(
                pk=otp.pk,
                is_used=False,
                attempts__lt=5,
                expires_at__gt=timezone.now()
            ).update(attempts=F("attempts") + 1)

            return False

    updated = OTPCode.objects.filter(
        pk=otp.pk,
        is_used=False,
        attempts__lt=5,
        expires_at__gt=timezone.now()
    ).update(is_used=True)

    return updated == 1
def verify_otp_and_get_customer(phone, code):
    phone = normalize_phone_number(phone)

    with transaction.atomic():
        if not validate_otp(phone, code):
            return None

        User = get_user_model()

        user, created = User.objects.get_or_create(
            phone_number=phone,
            defaults={
                "username": f"customer_{secrets.token_hex(16)}",
                "password": make_password(None),
            },
        )

        if not user.is_active or user.is_staff or user.is_superuser:
            return None

        return user