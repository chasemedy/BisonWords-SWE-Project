from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404
from django.urls import include, path, re_path


def spa(request, *args, **kwargs):
    """Send the React app for any page URL so client-side routes like /daily work on refresh."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        raise Http404("Frontend not built. Run `npm run build` in frontend/.")
    return FileResponse(open(index, "rb"), content_type="text/html")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("game.urls")),
    re_path(r"^(?!api/|admin/|static/|ws/).*$", spa),
]
