from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.organizations.application.organization_service import OrganizationService

from .exceptions import translate_domain_error
from .permissions import IsOrganizationMember
from .serializers import (
    AddMemberSerializer,
    ChangeRoleSerializer,
    OrganizationCreateSerializer,
    OrganizationMemberSerializer,
    OrganizationSerializer,
    OrganizationUpdateSerializer,
)


class OrganizationAPIView(APIView):
    """Base view that maps domain errors to API errors."""

    @property
    def service(self):
        return OrganizationService()

    def handle_exception(self, exc):
        translated = translate_domain_error(exc)
        return super().handle_exception(translated if translated is not None else exc)


class OrganizationListCreateView(OrganizationAPIView):
    def get(self, request):
        organizations = self.service.list_for_user(request.user)
        return Response(OrganizationSerializer(organizations, many=True).data)

    def post(self, request):
        payload = OrganizationCreateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        organization = self.service.create(request.user, **payload.validated_data)
        return Response(
            OrganizationSerializer(organization).data,
            status=status.HTTP_201_CREATED,
        )


class OrganizationDetailView(OrganizationAPIView):
    permission_classes = [IsAuthenticated, IsOrganizationMember]

    def get(self, request, organization_id):
        organization = self.service.get_for_user(request.user, organization_id)
        return Response(OrganizationSerializer(organization).data)

    def patch(self, request, organization_id):
        payload = OrganizationUpdateSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        organization = self.service.update(request.user, organization_id, **payload.validated_data)
        return Response(OrganizationSerializer(organization).data)

    def delete(self, request, organization_id):
        self.service.delete(request.user, organization_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrganizationMemberListView(OrganizationAPIView):
    permission_classes = [IsAuthenticated, IsOrganizationMember]

    def get(self, request, organization_id):
        members = self.service.list_members(request.user, organization_id)
        return Response(OrganizationMemberSerializer(members, many=True).data)

    def post(self, request, organization_id):
        payload = AddMemberSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        membership = self.service.add_member(
            request.user, organization_id, **payload.validated_data
        )
        return Response(
            OrganizationMemberSerializer(membership).data,
            status=status.HTTP_201_CREATED,
        )


class OrganizationMemberDetailView(OrganizationAPIView):
    permission_classes = [IsAuthenticated, IsOrganizationMember]

    def patch(self, request, organization_id, user_id):
        payload = ChangeRoleSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        membership = self.service.change_role(
            request.user,
            organization_id,
            user_id=user_id,
            role=payload.validated_data["role"],
        )
        return Response(OrganizationMemberSerializer(membership).data)

    def delete(self, request, organization_id, user_id):
        self.service.remove_member(request.user, organization_id, user_id=user_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
