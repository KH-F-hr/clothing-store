from rest_framework import serializers

from .utils import normalize_phone_number


class OTPRequestSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=20)

    def validate_phone_number(self, value):
        try:
            return normalize_phone_number(value)
        except ValueError:
            raise serializers.ValidationError(
                "Invalid mobile phone number."
            )
class OTPVerifySerializer(OTPRequestSerializer):
    code = serializers.RegexField(
        regex=r"\A[0-9]{6}\Z",
        error_messages={
            "invalid": "Verification code must contain 6 digits."
        }
    )