"""Entry point: FastAPI chat API + static HTML chat UI."""
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import PROJECT_ROOT
from .core import Workflow, SessionState, SafetyChecker
from .storage import RecordStore


# In-memory session storage (for MVP; use Redis/DB in production)
sessions: dict[str, SessionState] = {}
store = RecordStore()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    yield
    # shutdown
    pass


app = FastAPI(title="CBT Thought Record Agent", lifespan=lifespan)


class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    next_step: str
    finished: bool = False


def get_or_create_session(session_id: str | None) -> SessionState:
    sid = session_id or str(uuid.uuid4())
    if sid not in sessions:
        sessions[sid] = SessionState(session_id=sid)
    return sessions[sid]


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    safety = SafetyChecker()
    result = safety.check(req.message)
    if result.triggered and result.message:
        state = get_or_create_session(req.session_id)
        state.safety_triggered = True
        state.safety_message = result.message
        return ChatResponse(
            session_id=state.session_id,
            reply=result.message,
            next_step="SafetyInterrupt",
            finished=True,
        )

    state = get_or_create_session(req.session_id)
    wf = Workflow(state, store=store)
    out = wf.process(req.message)
    return ChatResponse(
        session_id=state.session_id,
        reply=out.get("question", out.get("reply", "How can I help?")),
        next_step=out.get("next_step", "CollectSituation"),
        finished=out.get("next_step") == "Finished",
    )


@app.get("/report")
async def report(
    session_id: str | None = None,
    limit: int = 10,
    format: str = "text",
):
    from .report import ReportGenerator
    gen = ReportGenerator(store)
    out = gen.generate(session_id=session_id, limit=limit, format=format)
    if format == "dict":
        return out
    return {"report": out}


# Simple chat UI
HTML = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>CBT Thought Record Agent</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: system-ui, sans-serif; max-width: 640px; margin: 0 auto; padding: 1rem; }
    #log { height: 320px; overflow-y: auto; border: 1px solid #ccc; padding: 1rem; margin-bottom: 1rem; }
    .user { color: #06c; margin: 0.5rem 0; }
    .agent { color: #080; margin: 0.5rem 0; }
    .step { font-size: 0.85em; color: #666; }
    form { display: flex; gap: 0.5rem; }
    input[type="text"] { flex: 1; padding: 0.5rem; }
    button { padding: 0.5rem 1rem; }
  </style>
</head>
<body>
  <h1>CBT Thought Record Agent</h1>
  <p>Have a conversation with the agent. Share what's on your mind — it will help you complete a thought record through natural dialogue.</p>
  <div id="log"></div>
  <form id="f">
    <input type="text" id="msg" placeholder="Your message..." autocomplete="off" />
    <button type="submit">Send</button>
  </form>
  <p id="session" style="font-size:0.8em;color:#888;"></p>
  <script>
    let sessionId = null;
    const log = document.getElementById('log');
    const msg = document.getElementById('msg');
    function add(tag, text, step) {
      const div = document.createElement('div');
      div.className = tag;
      if (step) div.innerHTML = '<span class="step">' + step + '</span><br>' + text;
      else div.textContent = text;
      log.appendChild(div);
      log.scrollTop = log.scrollHeight;
    }
    document.getElementById('f').onsubmit = async (e) => {
      e.preventDefault();
      const m = msg.value.trim();
      if (!m) return;
      add('user', m);
      msg.value = '';
      const r = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, message: m })
      });
      const j = await r.json();
      sessionId = j.session_id;
      document.getElementById('session').textContent = 'Session: ' + sessionId;
      add('agent', j.reply, j.next_step);
      if (j.finished) add('agent', 'Session paused. You can start a new one by sending another message.', null);
    };
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML


def run():
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    run()
