from django.conf import settings
from django.db import connection
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import permissions, status
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from django.views.generic import TemplateView


class HealthCheckView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        tags=["System"],
        summary="Health check",
        description="Checks application and database availability.",
        responses={
            200: inline_serializer(
                name="HealthCheckResponse",
                fields={
                    "status": serializers.CharField(),
                    "database": serializers.CharField(),
                },
            ),
            503: OpenApiResponse(description="Database connectivity check failed."),
        },
    )
    def get(self, request, *args, **kwargs):
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()

        return Response(
            {
                "status": "ok",
                "database": "ok",
            },
            status=status.HTTP_200_OK,
        )


class FrontendAppView(TemplateView):
    template_name = "index.html"

    def get_template_names(self):
        if not settings.FRONTEND_DIST_DIR.exists():
            raise FileNotFoundError(
                "Frontend build output is missing. Run 'cd frontend && npm run build' first."
            )
        return [self.template_name]
