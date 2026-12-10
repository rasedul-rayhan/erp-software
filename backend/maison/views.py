import mimetypes
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404


def website_file(request, path=""):
    root = Path(settings.WEBSITE_DIR).resolve()
    relative_path = path or "index.html"
    requested_path = (root / relative_path).resolve()

    if root not in requested_path.parents and requested_path != root:
        raise Http404
    if requested_path.is_dir():
        requested_path = requested_path / "index.html"
    if not requested_path.is_file():
        raise Http404

    content_type, _ = mimetypes.guess_type(requested_path.name)
    return FileResponse(
        requested_path.open("rb"),
        content_type=content_type or "application/octet-stream",
    )
