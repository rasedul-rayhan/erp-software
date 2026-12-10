from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import include, path, re_path
from django.contrib.admin import site
from crm.views import agent_dashboard, agent_orders

from .views import website_file

urlpatterns = [
    path("admin/agent-dashboard/", site.admin_view(agent_dashboard)),
    path("admin/agent-orders/", site.admin_view(agent_orders)),
    path("admin/", admin.site.urls),
    path("api/", include("store.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += staticfiles_urlpatterns()

urlpatterns += [
    re_path(r"^(?P<path>.*)$", website_file),
]
