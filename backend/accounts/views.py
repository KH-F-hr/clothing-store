from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.conf import settings
from .services import create_otp, validate_otp
from .serializers import OTPRequestSerializer, OTPVerifySerializer
from .services import create_otp, validate_otp, verify_otp_and_get_customer
from django.contrib.auth import login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .throttles import OTPRequestIPThrottle, OTPVerifyIPThrottle
from .sms import send_otp_sms

class PhoneValidationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = OTPRequestSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        return Response(
            {
                "message": "Phone number format is valid.",
                "phone_number": serializer.validated_data["phone_number"]
            },
            status=status.HTTP_200_OK
        )
@method_decorator(csrf_protect, name="dispatch")
class OTPRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPRequestIPThrottle]

    def post(self, request):
        if not settings.DEBUG:
            return Response(
                {"detail": "SMS provider is not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        serializer = OTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone = serializer.validated_data["phone_number"]

        try:
            code = create_otp(phone)
        except ValueError:
            return Response(
                {"detail": "Please wait before requesting another code."},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )
        send_otp_sms(phone, code)

        return Response(
            {"message": "OTP created for local testing. No SMS was sent."},
            status=status.HTTP_202_ACCEPTED
        )
class OTPVerifyView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPVerifyIPThrottle]
    def post(self, request):
        if not settings.DEBUG:
            return Response(
                {"detail": "OTP verification is not available."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone = serializer.validated_data["phone_number"]
        code = serializer.validated_data["code"]

        user = verify_otp_and_get_customer(phone, code)

        if user is None:
            return Response(
                {"detail": "Invalid or expired verification code."},
                status=status.HTTP_400_BAD_REQUEST
            )

        login(
            request,
            user,
            backend="django.contrib.auth.backends.ModelBackend"
        )

        return Response(
            {
                "message": "Login successful.",
                "user_id": user.pk
            },
            status=status.HTTP_200_OK
        )
class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        return Response(
            {
                "id": user.pk,
                "phone_number": user.phone_number
            },
            status=status.HTTP_200_OK
        )
@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)

        return Response(
            {"message": "Logged out successfully."},
            status=status.HTTP_200_OK
        )
@require_GET
@ensure_csrf_cookie
def csrf_cookie_view(request):
    return JsonResponse({
        "message": "CSRF cookie is ready."
    })