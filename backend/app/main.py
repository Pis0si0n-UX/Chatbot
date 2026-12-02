import os
from urllib.parse import urlsplit

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse


def parse_cors_origins(value: str) -> list[str]:
    """Split a comma-separated origin list into the exact origins browsers send.

    Entries are trimmed, empty ones are dropped and a single trailing "/" is
    removed. Raise ValueError naming the first entry that is still not
    scheme://host[:port] with scheme http or https.
    """
    origins: list[str] = []
    for part in value.split(","):
        entry = part.strip()
        if not entry:
            continue
        origin = entry.removesuffix("/")
        if not _is_origin(origin):
            raise ValueError(
                f"Invalid CORS_ORIGINS entry '{entry}': expected scheme://host[:port]"
                " with scheme http or https"
            )
        origins.append(origin)
    return origins


def _is_origin(value: str) -> bool:
    # Browsers never send a query, fragment, user info or whitespace in an Origin
    # header, and urlsplit lets an empty "?" or "#" and a space in the host through.
    if any(char in "?#@" or char.isspace() for char in value):
        return False
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return False
    return (
        parts.scheme in ("http", "https")
        and bool(parts.hostname)
        and not parts.path
        # .port is None for an empty port ("http://localhost:") and 0 for ":0".
        and not parts.netloc.endswith(":")
        and port != 0
    )


def create_app() -> FastAPI:
    app = FastAPI()
    # Unset or empty CORS_ORIGINS allows no cross-origin browser requests. An entry
    # that is not an http(s) origin once a single trailing "/" is dropped raises
    # ValueError, so the app refuses to start.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=parse_cors_origins(os.environ.get("CORS_ORIGINS", "")),
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    # Starlette sends response bodies on HEAD too, so send none, with GET's headers.
    @app.head("/health")
    async def health_head() -> Response:
        return Response(headers=JSONResponse(await health()).headers)

    return app


app = create_app()
