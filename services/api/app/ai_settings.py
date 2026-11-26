"""Loopback demo settings. Credentials stay in memory under the login token digest."""

from dataclasses import dataclass
from logging import getLogger
from threading import Lock
from time import monotonic
from typing import Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, SecretStr, StrictBool
from starlette.concurrency import run_in_threadpool

from app.identity import COOKIE, CurrentUser, digest, verify_origin
from app.model_gateway import (
    ARK_ORIGIN,
    DOUBAO_MODEL,
    FREE_MODEL,
    FREE_ORIGIN,
    FREE_VARIANT,
    CloudFailure,
    CloudGateway,
    CloudProvider,
    DoubaoGateway,
    ModelGateway,
    OpenRouterGateway,
)
from app.personalized_graph import probe_cloud_plan

router = APIRouter(prefix="/api/ai-settings", tags=["AI settings"])
logger = getLogger("uvicorn.error")
Mode = Literal["configured", "rules", "cloud"]


class CloudInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: CloudProvider
    model: str
    api_key: SecretStr
    activate: bool = False
    safe_trial_confirmed: StrictBool = False


class TestResult(BaseModel):
    status: Literal["ready"] | CloudFailure
    model: str | None = None


class SelectionInput(BaseModel):
    mode: Mode


class AISettingsView(BaseModel):
    mode: Mode
    model: str
    local_model: str | None = None
    provider: CloudProvider | None = None


@dataclass(frozen=True)
class VerifiedCloud:
    config: CloudInput
    json_object: bool = False


@dataclass
class Selection:
    expires: float
    mode: Mode = "configured"
    active: VerifiedCloud | None = None
    tested: tuple[VerifiedCloud, float] | None = None
    probe_serial: int = 0


class SessionAI:
    def __init__(self):
        self.lock = Lock()
        self.selections: dict[str, Selection] = {}

    def discard(self, key: str):
        with self.lock:
            self.selections.pop(key, None)

    def get(self, request: Request, *, create: bool = False) -> Selection | None:
        key = digest(request.cookies.get(COOKIE, ""))
        now = monotonic()
        for expired in [key for key, item in self.selections.items() if item.expires <= now]:
            del self.selections[expired]
        item = self.selections.get(key)
        if item is None and create:
            item = self.selections[key] = Selection(now + request.app.state.settings.session_minutes * 60)
        if item and item.tested and item.tested[1] <= now:
            item.tested = None
        return item


def local_demo(request: Request):
    settings = request.app.state.settings
    if not settings.demo_enabled or urlsplit(settings.web_origin).hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise HTTPException(404, "AI settings are available in local demo mode")


def personal_gateway(settings, *, is_test: bool = False) -> ModelGateway:
    if is_test:
        return ModelGateway(settings.model_copy(update={"model_mode": "DEMO"}))
    if settings.personalization_model_url:
        return ModelGateway(settings.model_copy(update={
            "model_mode": "LOCAL", "model_url": settings.personalization_model_url,
            "model_name": settings.personalization_model_name,
            "model_revision": settings.personalization_model_revision,
        }))
    if settings.model_mode != "LOCAL":
        return ModelGateway(settings.model_copy(update={"model_mode": "DEMO"}))
    return ModelGateway(settings)


def cloud_gateway(request: Request, verified: VerifiedCloud) -> CloudGateway:
    config = verified.config
    settings = request.app.state.settings
    if config.provider == "doubao":
        return DoubaoGateway(settings.model_copy(update={
            "model_mode": "API", "model_url": ARK_ORIGIN, "model_name": config.model,
            "model_key": config.api_key, "model_revision": "doubao-ark-v1-json",
        }))
    output = "json" if verified.json_object else "schema"
    return OpenRouterGateway(settings.model_copy(update={
        "model_mode": "API", "model_url": FREE_ORIGIN, "model_name": config.model,
        "model_key": config.api_key, "model_revision": "openrouter-free-v3-" + output,
    }), prefer_json_object=verified.json_object)


def selected_advice_gateway(request: Request, *, is_test: bool = False) -> ModelGateway:
    settings = request.app.state.settings
    if is_test:
        return personal_gateway(settings, is_test=True)
    store: SessionAI = request.app.state.ai_settings
    with store.lock:
        selection = store.get(request)
        if selection and selection.mode == "rules":
            return personal_gateway(settings, is_test=True)
        if selection and selection.active:
            return cloud_gateway(request, selection.active)
    return personal_gateway(settings)


def settings_view(request: Request, selection: Selection | None) -> AISettingsView:
    default = personal_gateway(request.app.state.settings)
    local = default.settings.model_name if default.connection() else None
    if selection and selection.active:
        config = selection.active.config
        return AISettingsView(mode="cloud", model=config.model, local_model=local, provider=config.provider)
    if selection and selection.mode == "rules":
        return AISettingsView(mode="rules", model="", local_model=local)
    return AISettingsView(mode="configured", model=local or "", local_model=local)


@router.get("", response_model=AISettingsView, dependencies=[Depends(local_demo)])
def read_settings(_user: CurrentUser, request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    store: SessionAI = request.app.state.ai_settings
    with store.lock:
        return settings_view(request, store.get(request))


@router.post("/test", response_model=TestResult, dependencies=[Depends(local_demo), Depends(verify_origin)],
             openapi_extra={"requestBody": {"required": True, "content": {
                 "application/json": {"schema": CloudInput.model_json_schema()},
             }}})
async def test_connection(_user: CurrentUser, request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    # Validate explicitly so framework error bodies never echo supplied credentials.
    try:
        raw = await request.body()
        if len(raw) > 4096:
            raise ValueError
        config = CloudInput.model_validate_json(raw)
    except ValueError:
        raise HTTPException(422, "Enter a valid API key and model") from None

    key = config.api_key.get_secret_value()
    is_doubao = config.provider == "doubao"
    if not 8 <= len(key) <= 512 or not key.isascii() or any(not char.isprintable() or char.isspace() for char in key):
        raise HTTPException(422, "ARK_INVALID_KEY" if is_doubao else "Enter a valid OpenRouter key")
    if is_doubao:
        if not DOUBAO_MODEL.fullmatch(config.model):
            raise HTTPException(422, "ARK_INVALID_MODEL_ID")
        if not config.safe_trial_confirmed:
            raise HTTPException(422, "ARK_TRIAL_REQUIRED")
    elif config.model != FREE_MODEL and not FREE_VARIANT.fullmatch(config.model):
        raise HTTPException(422, "Enter a valid OpenRouter free model")

    store: SessionAI = request.app.state.ai_settings
    with store.lock:
        selection = store.get(request, create=True)
        assert selection is not None
        selection.tested = None
        selection.probe_serial += 1
        serial = selection.probe_serial
    gateway = cloud_gateway(request, VerifiedCloud(config))
    demo = await run_in_threadpool(probe_cloud_plan, gateway)
    if is_doubao:
        logger.info("Ark plan verification: model=%s result=%s", config.model, gateway.failure if demo.degraded else "ready")
    if demo.degraded:
        return TestResult(status=gateway.failure, model=config.model if is_doubao else None)
    if config.provider == "openrouter" and config.model == FREE_MODEL and FREE_VARIANT.fullmatch(gateway.actual_model):
        config = config.model_copy(update={"model": gateway.actual_model})
    verified = VerifiedCloud(config, gateway.used_json_object)
    with store.lock:
        if store.get(request) is not selection or selection.probe_serial != serial:
            raise HTTPException(409, "AI settings changed. Test again.")
        if config.activate:
            selection.active = verified
            selection.mode = "cloud"
        else:
            selection.tested = (verified, monotonic() + 300)
    return TestResult(status="ready", model=gateway.actual_model)


@router.post("", response_model=AISettingsView, dependencies=[Depends(local_demo), Depends(verify_origin)])
def select_settings(payload: SelectionInput, _user: CurrentUser, request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    store: SessionAI = request.app.state.ai_settings
    with store.lock:
        selection = store.get(request, create=True)
        assert selection is not None
        if payload.mode == "cloud" and selection.tested is None:
            raise HTTPException(409, "Test the free model before enabling it")
        selection.probe_serial += 1
        selection.active = selection.tested[0] if payload.mode == "cloud" and selection.tested else None
        selection.tested = None
        selection.mode = payload.mode
        return settings_view(request, selection)
