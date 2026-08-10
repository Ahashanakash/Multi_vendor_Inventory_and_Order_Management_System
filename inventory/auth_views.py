from rest_framework import generics, permissions
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .auth_serializers import UserRegistrationSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/  ->  creates a user. Open to everyone."""

    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]


class MeView(APIView):
    """GET /api/auth/me/  ->  returns the logged-in user's info.
    Requires a valid access token in the Authorization header."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request):
        return Response(UserSerializer(request.user).data)