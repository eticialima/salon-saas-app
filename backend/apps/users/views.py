from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from salon.tenancy import BusinessScopedMixin
from .models import TeamMember
from .serializers import LoginSerializer, RegisterBusinessSerializer, TeamMemberSerializer, auth_payload


class TeamMemberViewSet(BusinessScopedMixin, viewsets.ModelViewSet):
    queryset = TeamMember.objects.all()
    serializer_class = TeamMemberSerializer
    read_roles = ['owner']
    write_roles = ['owner']
    search_fields = ['name', 'email', 'role']
    ordering_fields = ['name', 'email', 'role', 'active']


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(serializer.save())


@api_view(['POST'])
@permission_classes([AllowAny])
def register_business(request):
    serializer = RegisterBusinessSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(serializer.save(), status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    return Response(auth_payload(request.user))
