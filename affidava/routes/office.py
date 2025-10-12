"""Office add-in routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ..auth import require_user

router = APIRouter(
    prefix="/office",
    tags=["office"],
    dependencies=[Depends(require_user())],
)

try:
    templates = Jinja2Templates(directory="affidava/templates")
except AssertionError:  # pragma: no cover - optional dependency missing
    templates = None


@router.get("/taskpane", response_class=HTMLResponse)
async def taskpane(request: Request) -> HTMLResponse:
    """Render the Word task pane."""
    if templates is None:
        return HTMLResponse("<html><body><h1>Office Add-in</h1></body></html>")
    return templates.TemplateResponse("office_taskpane.html", {"request": request})


@router.get("/commands", response_class=HTMLResponse)
async def commands(request: Request) -> HTMLResponse:
    """Render command surface."""
    if templates is None:
        return HTMLResponse("<html><body><h1>Commands</h1></body></html>")
    return templates.TemplateResponse("office_commands.html", {"request": request})


@router.get("/outlook_taskpane", response_class=HTMLResponse)
async def outlook_taskpane(request: Request) -> HTMLResponse:
    """Render the Outlook task pane."""
    if templates is None:
        return HTMLResponse("<html><body><h1>Outlook Add-in</h1></body></html>")
    return templates.TemplateResponse("office_outlook_taskpane.html", {"request": request})
