from rest_framework.throttling import SimpleRateThrottle


class OTPRequestIPThrottle(SimpleRateThrottle):
    scope = "otp_request_ip"
    rate = "10/hour"

    def get_cache_key(self, request, view):
        ip = self.get_ident(request)

        return self.cache_format % {
            "scope": self.scope,
            "ident": ip
        }
class OTPVerifyIPThrottle(OTPRequestIPThrottle):
    scope = "otp_verify_ip"
    rate = "30/minute"