from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.sentiment import detect_mood
from app.ai_engine import generate_reply
from app.database import SessionLocal, ChatMessage, init_db

app = FastAPI()

app.add_middleware(SessionMiddleware, secret_key="supersecretkey123")
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

init_db()

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/chat")
async def chat(request: Request, message: str, personality: str = "friendly"):

    mood = detect_mood(message)

    if "session_id" not in request.session:
        request.session["session_id"] = str(id(request))

    session_id = request.session["session_id"]

    personality_prompts = {
        "friendly": "You are warm, casual, and friendly.",
        "teacher": "You explain clearly like a patient teacher.",
        "professional": "You respond formally and concisely.",
        "hero": "You speak boldly and motivationally like a hero."
    }

    personality_instruction = personality_prompts.get(
        personality,
        personality_prompts["friendly"]
    )

    db = SessionLocal()

    # Get previous messages from DB
    previous_messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.timestamp).all()

    conversation_history = []

    if not previous_messages:
        system_prompt = f"""
        You are MirAI, an emotionally intelligent assistant.
        {personality_instruction}
        The user currently feels {mood}.
        Respond appropriately.
        """
        conversation_history.append({"role": "system", "content": system_prompt})

        db.add(ChatMessage(
            session_id=session_id,
            role="system",
            content=system_prompt,
            personality=personality,
            mood=mood
        ))
        db.commit()
    else:
        for msg in previous_messages:
            conversation_history.append({
                "role": msg.role,
                "content": msg.content
            })

    conversation_history.append({"role": "user", "content": message})

    db.add(ChatMessage(
        session_id=session_id,
        role="user",
        content=message,
        personality=personality,
        mood=mood
    ))
    db.commit()

    reply = generate_reply(conversation_history)

    db.add(ChatMessage(
        session_id=session_id,
        role="assistant",
        content=reply,
        personality=personality,
        mood=mood
    ))
    db.commit()

    db.close()

    return {
        "reply": reply,
        "detected_mood": mood,
        "personality": personality
    }