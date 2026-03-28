from django.test import SimpleTestCase
from django.urls import Resolver404, resolve

from apps.core.views import FrontendAppView


class FrontendRoutingTests(SimpleTestCase):
    def test_frontend_routes_are_served_by_spa_view(self):
        match = resolve("/verify-email/confirm")
        self.assertIs(match.func.view_class, FrontendAppView)

    def test_static_urls_are_not_captured_by_spa_view(self):
        with self.assertRaises(Resolver404):
            resolve("/static/assets/index.js")
