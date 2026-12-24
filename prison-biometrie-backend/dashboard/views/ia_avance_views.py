# dashboard/views/ia_avance_views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from core.access import NATIONAL_READ_ROLES, accessible_establishment_ids
from dashboard.services.ia_avance_service import IAAvanceService
from users.permissions import HasDynamicPermission


class DashboardIAAvanceAPIView(APIView):
    """
    Dashboard IA avancé (REST)
    """
    permission_classes = [HasDynamicPermission]

    def get_permissions(self):
        self.permission_code = "view_dashboard_ia_avance"
        return [HasDynamicPermission()]

    def get(self, request):
        user = request.user
        if user.is_superuser or user.role in NATIONAL_READ_ROLES:
            prison_ids = None
        else:
            prison_ids = accessible_establishment_ids(user)
            if not prison_ids:
                return Response(
                    {"detail": "Aucun établissement n'est affecté à ce compte."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        data = IAAvanceService.get_dashboard_avance(prison_ids=prison_ids)
        return Response(data)