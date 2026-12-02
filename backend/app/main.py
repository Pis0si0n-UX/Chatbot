import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


def parse_cors_origins(value: str) -> list[str]:
    """Split a comma-separated origin list, trimming entries and dropping empty ones."""
    return [origin.strip() for origin in value.split(",") if origin.strip()]


def create_app() -> FastAPI:
    app = FastAPI()
    # Unset or empty CORS_ORIGINS allows no cross-origin browser requests.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=parse_cors_origins(os.environ.get("CORS_ORIGINS", "")),
    )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
