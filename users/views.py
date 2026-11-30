from rest_framework import generics, permissions
from .serializers import RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MeView(generics.RetrieveAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenSerializer


class LoginView(TokenObtainPairView):
    serializer_class = CustomTokenSerializer

