"""Office add-in routes."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ..core.auth import get_auth_dependency

router = APIRouter(prefix="/office", tags=["office"], dependencies=[get_auth_dependency()])
templates = Jinja2Templates(directory="affidava/templates")


@router.get("/taskpane", response_class=HTMLResponse)
async def taskpane(request: Request) -> HTMLResponse:
    """Render the Word task pane."""
    return templates.TemplateResponse("office_taskpane.html", {"request": request})


@router.get("/commands", response_class=HTMLResponse)
async def commands(request: Request) -> HTMLResponse:
    """Render command surface."""
    return templates.TemplateResponse("office_commands.html", {"request": request})


@router.get("/outlook_taskpane", response_class=HTMLResponse)
async def outlook_taskpane(request: Request) -> HTMLResponse:
    """Render the Outlook task pane."""
    return templates.TemplateResponse("office_outlook_taskpane.html", {"request": request})
