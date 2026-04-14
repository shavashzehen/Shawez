from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, Field

from nova.brain import smart_response, spoken_to_command
from nova.memory import add_log, init_db, recent_logs
from nova.system_control import (
    create_text_note,
    list_directory,
    open_app,
    open_website,
    set_volume,
    take_screenshot,
)
from nova.voice import VoiceEngine
from nova.whatsapp import build_whatsapp_web_link

SECRET_KEY = os.getenv("NOVA_SECRET_KEY", "change-this-secret")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

ADMIN_USER = os.getenv("NOVA_ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("NOVA_ADMIN_PASS", "change-me-now")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
ADMIN_PASS_HASH = pwd_context.hash(ADMIN_PASS)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")
app = FastAPI(title="NOVA API", version="1.2.0")


class CommandRequest(BaseModel):
    command: str = Field(min_length=2)
    arg1: str | None = None
    arg2: str | None = None


class ChatRequest(BaseModel):
    text: str = Field(min_length=1)


class VoiceTextRequest(BaseModel):
    text: str = Field(min_length=1)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


voice_engine: VoiceEngine | None = None


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def authenticate_user(username: str, password: str) -> bool:
    if username != ADMIN_USER:
        return False
    return verify_password(password, ADMIN_PASS_HASH)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError as exc:
        raise credentials_exception from exc
    return username


def execute_command(req: CommandRequest) -> dict:
    cmd = req.command.lower().strip()

    if cmd == "open_app" and req.arg1:
        return {"status": open_app(req.arg1)}
    if cmd == "open_website" and req.arg1:
        return {"status": open_website(req.arg1)}
    if cmd == "note" and req.arg1 and req.arg2:
        return {"status": create_text_note(req.arg1, req.arg2)}
    if cmd == "whatsapp_link" and req.arg1 and req.arg2:
        return {"status": "ok", "url": build_whatsapp_web_link(req.arg1, req.arg2)}
    if cmd == "volume" and req.arg1:
        return {"status": set_volume(req.arg1)}
    if cmd == "screenshot":
        return {"status": take_screenshot()}
    if cmd == "list_files":
        return {"status": "ok", "files": list_directory(req.arg1 or ".")}

    raise HTTPException(status_code=400, detail="Unsupported or incomplete command")


@app.on_event("startup")
async def startup_event() -> None:
    global voice_engine
    init_db()
    add_log("info", "NOVA started")
    try:
        voice_engine = VoiceEngine()
    except Exception as exc:
        add_log("warning", f"Voice engine unavailable: {exc}")
        voice_engine = None


@app.post("/token", response_model=LoginResponse)
async def login(form_data: OAuth2PasswordRequestForm = Depends()) -> LoginResponse:
    ok = authenticate_user(form_data.username, form_data.password)
    if not ok:
        raise HTTPException(status_code=401, detail="Incorrect username or password")

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": form_data.username}, expires_delta=access_token_expires
    )
    return LoginResponse(access_token=access_token)


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> str:
    return DASHBOARD_HTML


@app.get("/status")
async def status(_: str = Depends(get_current_user)) -> dict:
    return {
        "name": "NOVA",
        "auth_user": ADMIN_USER,
        "voice_ready": voice_engine is not None,
        "commands": [
            "open_app",
            "open_website",
            "note",
            "whatsapp_link",
            "volume",
            "screenshot",
            "list_files",
        ],
    }


@app.get("/logs")
async def logs(_: str = Depends(get_current_user)) -> list[dict]:
    return recent_logs(100)


@app.post("/chat")
async def chat(req: ChatRequest, _: str = Depends(get_current_user)) -> dict:
    return {"reply": smart_response(req.text)}


@app.post("/command")
async def command(req: CommandRequest, _: str = Depends(get_current_user)) -> dict:
    return execute_command(req)


@app.post("/voice/parse")
async def voice_parse(req: VoiceTextRequest, _: str = Depends(get_current_user)) -> dict:
    mapped = spoken_to_command(req.text)
    if not mapped:
        return {"status": "ignored", "spoken": req.text}
    result = execute_command(CommandRequest(**mapped))
    return {"spoken": req.text, "mapped": mapped, "result": result}


@app.post("/voice/listen-once")
async def voice_listen_once(_: str = Depends(get_current_user)) -> dict:
    if voice_engine is None:
        raise HTTPException(status_code=503, detail="Voice engine not available")

    try:
        spoken = voice_engine.listen_once()
        mapped = spoken_to_command(spoken)
        if not mapped:
            return {"spoken": spoken, "status": "heard_only"}
        result = execute_command(CommandRequest(**mapped))
        return {"spoken": spoken, "mapped": mapped, "result": result}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Voice listen failed: {exc}") from exc


@app.websocket("/ws")
async def ws_commands(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            message = data.get("message", "")
            reply = smart_response(message)
            await websocket.send_json({"reply": reply})
    except WebSocketDisconnect:
        add_log("info", "WebSocket disconnected")


DASHBOARD_HTML = """
<!doctype html>
<html>
<head>
  <meta charset=\"utf-8\" />
  <title>NOVA Dashboard</title>
  <style>
    body { background:#0b1020; color:#d9e3ff; font-family:Arial,sans-serif; margin:0; }
    .wrap { max-width:960px; margin:30px auto; padding:20px; }
    .card { background:#121a33; border:1px solid #2a3d7a; border-radius:14px; padding:16px; margin-bottom:16px; }
    button { background:#3c63ff; color:#fff; border:0; border-radius:8px; padding:8px 12px; cursor:pointer; margin-right:8px; margin-top:8px; }
    input { background:#0f1730; color:#fff; border:1px solid #2a3d7a; border-radius:8px; padding:8px; margin-right:8px; margin-top:8px; }
    #logs,#status,#voiceOut { max-height:180px; overflow:auto; white-space:pre-wrap; }
    .ok { color:#67ffb1; }
  </style>
</head>
<body>
<div class=\"wrap\">
  <h1>🛰️ NOVA Control Panel</h1>
  <div class=\"card\">
    <h3>Authentication</h3>
    <input id=\"u\" placeholder=\"username\" value=\"admin\" />
    <input id=\"p\" placeholder=\"password\" type=\"password\" />
    <button onclick=\"login()\">Login</button>
    <p id=\"auth\"></p>
  </div>

  <div class=\"card\">
    <h3>Command Center</h3>
    <button onclick=\"runCmd('open_app','vscode','')\">Open VS Code</button>
    <button onclick=\"runCmd('open_app','chrome','')\">Open Chrome</button>
    <button onclick=\"runCmd('open_website','https://example.com','')\">Open Website</button>
    <button onclick=\"runCmd('note','quick','NOVA quick note')\">Save Note</button>
    <button onclick=\"runCmd('volume','up','')\">Vol +</button>
    <button onclick=\"runCmd('volume','down','')\">Vol -</button>
    <button onclick=\"runCmd('screenshot','','')\">Screenshot</button>
    <button onclick=\"runCmd('list_files','.','')\">List Files</button>
    <p id=\"cmdStatus\" class=\"ok\"></p>
  </div>

  <div class=\"card\">
    <h3>Voice Command</h3>
    <input id=\"voiceText\" placeholder=\"e.g. open chrome / screenshot lo\" />
    <button onclick=\"parseVoice()\">Run Spoken Text</button>
    <button onclick=\"listenOnce()\">Listen Once (Mic)</button>
    <div id=\"voiceOut\"></div>
  </div>

  <div class=\"card\">
    <h3>Status</h3>
    <button onclick=\"loadStatus()\">Refresh Status</button>
    <div id=\"status\"></div>
  </div>

  <div class=\"card\">
    <h3>Logs</h3>
    <button onclick=\"loadLogs()\">Refresh Logs</button>
    <div id=\"logs\"></div>
  </div>
</div>
<script>
let token = '';
async function login(){
  const body = new URLSearchParams({username:u.value,password:p.value});
  const res = await fetch('/token',{method:'POST',body});
  if(!res.ok){ auth.textContent = 'Login failed'; return; }
  const data = await res.json(); token = data.access_token; auth.textContent = 'Authenticated ✅';
}
async function runCmd(command,arg1,arg2){
  const res = await fetch('/command',{method:'POST',headers:{'Content-Type':'application/json','Authorization':`Bearer ${token}`},body: JSON.stringify({command,arg1,arg2})});
  cmdStatus.textContent = JSON.stringify(await res.json(),null,2);
}
async function parseVoice(){
  const res = await fetch('/voice/parse',{method:'POST',headers:{'Content-Type':'application/json','Authorization':`Bearer ${token}`},body: JSON.stringify({text:voiceText.value})});
  voiceOut.textContent = JSON.stringify(await res.json(),null,2);
}
async function listenOnce(){
  const res = await fetch('/voice/listen-once',{method:'POST',headers:{'Authorization':`Bearer ${token}`}});
  voiceOut.textContent = JSON.stringify(await res.json(),null,2);
}
async function loadStatus(){
  const res = await fetch('/status',{headers:{'Authorization':`Bearer ${token}`}});
  status.textContent = JSON.stringify(await res.json(),null,2);
}
async function loadLogs(){
  const res = await fetch('/logs',{headers:{'Authorization':`Bearer ${token}`}});
  logs.textContent = JSON.stringify(await res.json(),null,2);
}
</script>
</body>
</html>
"""
