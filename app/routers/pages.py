from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.prompts.lewis_system import LEWIS_WELCOME_RU

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "index.html", {})


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {})


@router.get("/messenger", response_class=HTMLResponse)
def messenger_page(request: Request):
    return templates.TemplateResponse(request, "messenger.html", {})


@router.get("/ai", response_class=HTMLResponse)
def ai_page(request: Request):
    return templates.TemplateResponse(
        request,
        "ai-chat.html",
        {"lewis_welcome": LEWIS_WELCOME_RU},
    )


@router.get("/memory", response_class=HTMLResponse)
def memory_page(request: Request):
    return templates.TemplateResponse(request, "memory.html", {})


@router.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    return templates.TemplateResponse(request, "admin.html", {})


@router.get("/chat-ui", response_class=HTMLResponse)
def legacy_chat(request: Request):
    return templates.TemplateResponse(
        request,
        "ai-chat.html",
        {"lewis_welcome": LEWIS_WELCOME_RU},
    )
