from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes_auth import router as auth_router
from app.api.routes_history import router as history_router
from app.api.routes_scoring import router as scoring_router
from app.core.auth import get_secret
from app.db.session import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_secret()
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Credit Scoring Tool", version="0.4.0", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(scoring_router)
app.include_router(history_router)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Do not echo passwords, financial inputs, or non-finite numbers.
    errors = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.get("/health")
def health_check():
    return {"status": "ok"}


STATIC_DIR = Path(__file__).resolve().parent / "app" / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(
        STATIC_DIR / "index.html",
        headers={
            "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
