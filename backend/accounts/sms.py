from django.conf import settings


def send_otp_sms(phone, code):
    if not settings.DEBUG:
        raise RuntimeError("SMS provider is not configured.")

    print(f"[LOCAL TEST ONLY] OTP for {phone}: {code}")