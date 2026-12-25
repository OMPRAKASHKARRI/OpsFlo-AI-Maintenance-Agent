"""FastAPI application factory."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.core.config import Settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import AuditLogger, configure_logging
from app.database.connection import init_db, make_engine, make_session_factory
from app.shared.groq_client import GroqClient
from app.task1_maintenance_agent.router import router as maintenance_router
from app.task5_tool_calling.router import router as tools_router


def create_app(settings: Settings | None = None, llm=None) -> FastAPI:
    settings = settings or Settings.from_env()
    configure_logging(settings.log_level)
    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        init_db(engine)
        yield
        engine.dispose()

    app = FastAPI(title="OpsFlo AI Assignment", version="1.0.0", lifespan=lifespan)
    app.state.session_factory = make_session_factory(engine)
    app.state.llm = llm or GroqClient(settings)
    app.state.audit = AuditLogger(settings.audit_log_path)
    register_exception_handlers(app)
    app.include_router(maintenance_router)
    app.include_router(tools_router)

    @app.get("/health", tags=["Health"])
    def health():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok", "groq_configured": bool(settings.groq_api_key)}

    return app


app = create_app()
