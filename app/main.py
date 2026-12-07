import logging
import os
import secrets
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from markitdown import MarkItDown
from starlette.middleware.sessions import SessionMiddleware

logger = logging.getLogger("markitdown.web")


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

ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx", ".csv",
    ".json", ".xml", ".html", ".txt", ".zip", ".epub", ".mp3", ".wav",
}

DEFAULT_LANG = "id"
SUPPORTED_LANGS = ("id", "en")

TRANSLATIONS = {
    "id": {
        "brand_subtitle": "Dokumen apapun menjadi Markdown",
        "language": "Bahasa",
        "logout": "Logout",
        "auth_disabled": "Auth: Disabled",
        "upload_title": "Unggah Dokumen",
        "upload_hint": "Maksimal {} MB per file",
        "dropzone_title": "Klik atau seret file ke sini",
        "convert_btn": "Konversi ke Markdown",
        "output_title": "Hasil Markdown",
        "copy_btn": "Copy MD",
        "download_btn": "Download .md",
        "output_placeholder": "Output Markdown akan muncul di sini...",
        "status_converting": "Mengonversi...",
        "status_success": "Berhasil dikonversi ke Markdown.",
        "status_error_default": "Gagal mengonversi file.",
        "status_generic_error": "Terjadi kesalahan.",
        "status_copied": "Markdown disalin ke clipboard.",
        "status_copy_failed": "Gagal menyalin ke clipboard.",
        "login_subtitle": "Masuk untuk mulai mengonversi dokumen",
        "username": "Username",
        "password": "Password",
        "sign_in": "Masuk",
        "error_invalid": "Username atau password salah.",
        "auth_required": "Autentikasi diperlukan. Silakan login terlebih dahulu.",
        "file_too_large": "File melebihi batas {} MB.",
        "unsupported_format": "Format file tidak didukung.",
        "convert_failed": "Gagal mengonversi file. Silakan coba lagi.",
    },
    "en": {
        "brand_subtitle": "Turn any document into Markdown",
        "language": "Language",
        "logout": "Logout",
        "auth_disabled": "Auth: Disabled",
        "upload_title": "Upload Document",
        "upload_hint": "Maximum {} MB per file",
        "dropzone_title": "Click or drag a file here",
        "convert_btn": "Convert to Markdown",
        "output_title": "Markdown Output",
        "copy_btn": "Copy MD",
        "download_btn": "Download .md",
        "output_placeholder": "Markdown output will appear here...",
        "status_converting": "Converting...",
        "status_success": "Successfully converted to Markdown.",
        "status_error_default": "Failed to convert the file.",
        "status_generic_error": "Something went wrong.",
        "status_copied": "Markdown copied to clipboard.",
        "status_copy_failed": "Failed to copy to clipboard.",
        "login_subtitle": "Sign in to start converting documents",
        "username": "Username",
        "password": "Password",
        "sign_in": "Sign in",
        "error_invalid": "Incorrect username or password.",
        "auth_required": "Authentication required. Please sign in first.",
        "file_too_large": "File exceeds the {} MB limit.",
        "unsupported_format": "Unsupported file format.",
        "convert_failed": "Failed to convert the file. Please try again.",
    },
}


def get_lang(request: Request) -> str:
    candidate = request.query_params.get("lang")
    if candidate in SUPPORTED_LANGS:
        request.session["lang"] = candidate
        return candidate
    stored = request.session.get("lang")
    if stored in SUPPORTED_LANGS:
        return stored
    return DEFAULT_LANG


def translations_for(lang: str) -> dict:
    return TRANSLATIONS.get(lang, TRANSLATIONS[DEFAULT_LANG])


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


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
    )
    return response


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
    lang = get_lang(request)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": None, "lang": lang, "t": translations_for(lang)},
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
    lang = get_lang(request)
    t = translations_for(lang)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": t["error_invalid"], "lang": lang, "t": t},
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
    lang = get_lang(request)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "auth_enabled": AUTH_ENABLED,
            "username": request.session.get("username", ""),
            "max_upload_mb": MAX_UPLOAD_MB,
            "lang": lang,
            "t": translations_for(lang),
        },
    )


@app.post("/api/convert")
async def convert(request: Request, file: UploadFile = File(...)):
    lang = get_lang(request)
    t = translations_for(lang)
    if not is_authenticated(request):
        return JSONResponse({"detail": t["auth_required"]}, status_code=401)

    original_name = file.filename or "file"
    if Path(original_name).suffix.lower() not in ALLOWED_EXTENSIONS:
        await file.close()
        return JSONResponse({"detail": t["unsupported_format"]}, status_code=400)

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
                        {"detail": t["file_too_large"].format(MAX_UPLOAD_MB)},
                        status_code=413,
                    )
                tmp.write(chunk)

        markitdown = MarkItDown(enable_plugins=False)
        result = markitdown.convert_local(tmp_path)

        out_name = Path(original_name).stem + ".md"
        return JSONResponse(
            {"filename": out_name, "markdown": result.text_content or ""}
        )
    except Exception:  # noqa: BLE001
        logger.exception("Document conversion failed")
        return JSONResponse({"detail": t["convert_failed"]}, status_code=500)
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        await file.close()
