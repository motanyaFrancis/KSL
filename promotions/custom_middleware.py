# custom_middleware.py
from django.shortcuts import redirect


class SessionTimeoutMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.session.get_expiry_age() <= 0:
            return redirect("auth")
        return self.get_response(request)
