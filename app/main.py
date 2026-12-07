import os
import secrets
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from markitdown import MarkItDown
from starlette.middleware.sessions import SessionMiddleware


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


AUTH_ENABLED = env_bool("AUTH_ENABLED", True)
APP_USERNAME = os.getenv("APP_USERNAME", "admin")
APP_PASSWORD = os.getenv("APP_PASSWORD", "")
SECRET_KEY = os.getenv("SECRET_KEY", "")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))
HTTPS_ONLY = env_bool("HTTPS_ONLY", False)

MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="MarkItDown Web Converter")

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY or os.urandom(32).hex(),
    session_cookie="markitdown_session",
    same_site="lax",
    https_only=HTTPS_ONLY,
)


def is_authenticated(request: Request) -> bool:
    if not AUTH_ENABLED:
        return True
    return request.session.get("authenticated") is True


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if not AUTH_ENABLED:
        return RedirectResponse(url="/", status_code=303)
    if is_authenticated(request):
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": None},
    )


@app.post("/login")
async def login_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
):
    if not AUTH_ENABLED:
        return RedirectResponse(url="/", status_code=303)
    username_ok = secrets.compare_digest(username, APP_USERNAME)
    password_ok = secrets.compare_digest(password, APP_PASSWORD)
    if username_ok and password_ok:
        request.session["authenticated"] = True
        request.session["username"] = username
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": "Username atau password salah."},
        status_code=401,
    )


@app.post("/logout")
async def logout(request: Request):
    if not AUTH_ENABLED:
        return RedirectResponse(url="/", status_code=303)
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    if not is_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "auth_enabled": AUTH_ENABLED,
            "username": request.session.get("username", ""),
            "max_upload_mb": MAX_UPLOAD_MB,
        },
    )


@app.post("/api/convert")
async def convert(request: Request, file: UploadFile = File(...)):
    if not is_authenticated(request):
        return JSONResponse(
            {"detail": "Autentikasi diperlukan. Silakan login terlebih dahulu."},
            status_code=401,
        )

    original_name = file.filename or "file"
    tmp_path = None
    try:
        size = 0
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp_path = tmp.name
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    return JSONResponse(
                        {"detail": f"File melebihi batas {MAX_UPLOAD_MB} MB."},
                        status_code=413,
                    )
                tmp.write(chunk)

        markitdown = MarkItDown(enable_plugins=False)
        result = markitdown.convert_local(tmp_path)

        out_name = Path(original_name).stem + ".md"
        return JSONResponse(
            {"filename": out_name, "markdown": result.text_content or ""}
        )
    except Exception as exc:  # noqa: BLE001
        return JSONResponse(
            {"detail": f"Gagal mengonversi file: {exc}"},
            status_code=500,
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        await file.close()
