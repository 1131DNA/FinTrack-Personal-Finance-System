from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.users.serializers import ChangePasswordSerializer, RegisterSerializer, UserProfileSerializer


class RegisterView(generics.CreateAPIView):
    """用户注册:创建用户并复制默认分类。"""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {'id': user.id, 'username': user.username, 'message': '注册成功,请登录'},
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """登录:返回 access/refresh token 与用户信息。"""

    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        from apps.users.serializers import UserProfileSerializer

        user = self.get_user_from_username(request.data.get('username'))
        response.data['user'] = UserProfileSerializer(user).data if user else None
        return response

    def get_user_from_username(self, username):
        from apps.users.models import User

        if not username:
            return None
        return User.objects.filter(username=username).first()


class ProfileView(generics.RetrieveUpdateAPIView):
    """当前用户个人信息。"""

    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    """修改密码。"""

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'message': '密码修改成功,请重新登录'})
