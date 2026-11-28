import os
import secrets
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from markitdown import MarkItDown
from starlette.middleware.sessions import SessionMiddleware

APP_USERNAME = os.getenv("APP_USERNAME", "admin")
APP_PASSWORD = os.getenv("APP_PASSWORD", "")
SECRET_KEY = os.getenv("SECRET_KEY", "")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "50"))
HTTPS_ONLY = os.getenv("HTTPS_ONLY", "false").strip().lower() in ("1", "true", "yes", "on")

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
    return request.session.get("authenticated") is True


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if is_authenticated(request):
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(
        "login.html",
        {"request": request, "error": None},
    )


@app.post("/login")
async def login_submit(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
):
    username_ok = secrets.compare_digest(username, APP_USERNAME)
    password_ok = secrets.compare_digest(password, APP_PASSWORD)
    if username_ok and password_ok:
        request.session["authenticated"] = True
        request.session["username"] = username
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(
        "login.html",
        {"request": request, "error": "Username atau password salah."},
        status_code=401,
    )


@app.post("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    if not is_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "username": request.session.get("username", ""),
            "max_upload_mb": MAX_UPLOAD_MB,
        },
    )


@app.post("/api/convert")
async def convert(request: Request, file: UploadFile = File(...)):
    if not is_authenticated(request):
        return RedirectResponse(url="/login", status_code=303)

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
