from rest_framework.throttling import ScopedRateThrottle


class AuthBurstRateThrottle(ScopedRateThrottle):
    scope = "auth_burst"


class AuthSustainedRateThrottle(ScopedRateThrottle):
    scope = "auth_sustained"


class PasswordResetRateThrottle(ScopedRateThrottle):
    scope = "password_reset"


class VerificationRateThrottle(ScopedRateThrottle):
    scope = "verification"

