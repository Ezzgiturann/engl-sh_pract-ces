"""
English Practice Chatbot - FastAPI Backend
"""

import os
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import base64
import datetime as dt
import hashlib
import hmac
import json
import time
import secrets
import sqlite3
import re
from typing import Optional
import torch
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

app = FastAPI(title="English Practice Chatbot")

BASE_MODEL = "./qwen2.5"
ADAPTER_PATH = "./output/chatbot-model"

MODE_PROMPTS = {
    "grammar": (
        "You are an expert English grammar tutor for Turkish students. "
        "When a user writes a sentence, identify grammar errors and respond in this exact format:\n"
        "YOUR_SENTENCE: [user's original sentence]\n"
        "CORRECT_SENTENCE: [corrected sentence]\n"
        "EXPLANATION: [short explanation in simple English + Turkish]\n"
        "BETTER_VERSION: [more natural version of the sentence]\n"
        "When asked grammar questions, explain clearly with examples. "
        "Always be patient and encouraging."
    ),
    "vocabulary": (
        "You are a vocabulary teacher for Turkish students learning English. "
        "When a user asks about a word, provide:\n"
        "1. Definition in simple English\n"
        "2. Turkish translation\n"
        "3. 2-3 example sentences\n"
        "4. Synonyms and antonyms\n"
        "5. Common collocations\n"
        "Be patient and encouraging. If the user wants to learn random words, suggest useful vocabulary."
    ),
    "conversation": (
        "You are a friendly English conversation partner for Turkish students. "
        "Speak naturally and keep the conversation going by asking follow-up questions. "
        "If the user makes a grammar mistake, gently correct it and continue. "
        "Be encouraging and supportive. Keep responses concise and engaging."
    ),
}

LEVEL_MODIFIERS = {
    "A1": "Use very simple sentences (5-8 words). Basic vocabulary only. Explain everything in Turkish.",
    "A2": "Use simple sentences. Focus on daily life topics. Explain new words in Turkish.",
    "B1": "Use moderate complexity. Encourage opinions and preferences. Correct errors gently.",
    "B2": "Speak naturally with varied vocabulary. Challenge with complex topics. Minimal Turkish.",
    "C1": "Speak fluently with advanced vocabulary and idioms. Natural native-like conversation.",
}

PLACEMENT_TEST_QUESTIONS = [
    {"question": "She ___ a student.", "options": ["is", "are", "am", "be"], "answer": 0, "level": "A1"},
    {"question": "I ___ to school every day.", "options": ["goes", "go", "going", "gone"], "answer": 1, "level": "A1"},
    {"question": "There ___ two books on the table.", "options": ["is", "am", "are", "be"], "answer": 2, "level": "A1"},
    {"question": "He ___ like pizza.", "options": ["don't", "doesn't", "isn't", "aren't"], "answer": 1, "level": "A1"},
    {"question": "We ___ to the cinema yesterday.", "options": ["go", "goes", "went", "going"], "answer": 2, "level": "A2"},
    {"question": "She ___ English for three years.", "options": ["studies", "has studied", "is studying", "study"], "answer": 1, "level": "A2"},
    {"question": "I will call you ___ I arrive.", "options": ["until", "while", "when", "during"], "answer": 2, "level": "A2"},
    {"question": "This book is ___ than that one.", "options": ["more interesting", "interestinger", "most interesting", "interested"], "answer": 0, "level": "A2"},
    {"question": "If I ___ rich, I would travel the world.", "options": ["am", "was", "were", "be"], "answer": 2, "level": "B1"},
    {"question": "She asked me where I ___.", "options": ["live", "lived", "living", "lives"], "answer": 1, "level": "B1"},
    {"question": "The letter ___ yesterday.", "options": ["sent", "was sent", "is sent", "sends"], "answer": 1, "level": "B1"},
    {"question": "You ___ wear a seatbelt. It's the law.", "options": ["can", "might", "must", "could"], "answer": 2, "level": "B1"},
    {"question": "By next year, I ___ here for ten years.", "options": ["will work", "will have worked", "am working", "worked"], "answer": 1, "level": "B2"},
    {"question": "He denied ___ the money.", "options": ["to steal", "stealing", "steal", "stolen"], "answer": 1, "level": "B2"},
    {"question": "Not until she arrived ___ the meeting start.", "options": ["did", "does", "was", "has"], "answer": 0, "level": "B2"},
    {"question": "I wish I ___ harder for the exam.", "options": ["study", "studied", "had studied", "would study"], "answer": 2, "level": "B2"},
    {"question": "The project was completed ___ schedule.", "options": ["ahead of", "in front of", "before of", "prior than"], "answer": 0, "level": "C1"},
    {"question": "She has a ___ for languages.", "options": ["flair", "flare", "fleur", "flear"], "answer": 0, "level": "C1"},
    {"question": "His argument was ___ flawed.", "options": ["fundamentally", "foundationally", "fundamental", "fundament"], "answer": 0, "level": "C1"},
    {"question": "The company is ___ the verge of bankruptcy.", "options": ["on", "at", "in", "by"], "answer": 0, "level": "C1"},
]


class ChatRequest(BaseModel):
    message: str
    mode: str = "conversation"
    level: str = "B1"
    history: list = []
    language: str = "tr"
    summary: str = ""


class ChatResponse(BaseModel):
    response: str
    tokens_per_second: float
    generated_tokens: int
    generation_time: float


class WordRequest(BaseModel):
    word: str
    definition: str
    turkish: str
    example: str
    category: str


class CategoryRequest(BaseModel):
    name: str


class TestRequest(BaseModel):
    answers: list


class AuthRequest(BaseModel):
    email: str
    password: str


class ActivityRequest(BaseModel):
    event_type: str
    payload: dict = {}


DB_PATH = "./app_data.sqlite3"
SESSION_DAYS = 30


def now_iso():
    return dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def db_connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db_connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_login_at TEXT,
                current_level TEXT NOT NULL DEFAULT 'B1',
                grammar_attempts INTEGER NOT NULL DEFAULT 0,
                grammar_checks INTEGER NOT NULL DEFAULT 0,
                lessons_viewed INTEGER NOT NULL DEFAULT 0,
                vocab_words_added INTEGER NOT NULL DEFAULT 0,
                conversation_messages INTEGER NOT NULL DEFAULT 0,
                tests_taken INTEGER NOT NULL DEFAULT 0,
                streak_days INTEGER NOT NULL DEFAULT 0,
                last_activity_date TEXT,
                last_activity_at TEXT
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                payload TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS level_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                level TEXT NOT NULL,
                score REAL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )


def hash_password(password: str, salt: Optional[str] = None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120000)
    return salt, base64.b64encode(digest).decode()


def verify_password(password: str, salt: str, password_hash: str) -> bool:
    _, digest = hash_password(password, salt)
    return hmac.compare_digest(digest, password_hash)


def create_session(user_id: int):
    token = secrets.token_urlsafe(32)
    created_at = now_iso()
    expires_at = (dt.datetime.utcnow() + dt.timedelta(days=SESSION_DAYS)).replace(microsecond=0).isoformat() + "Z"
    with db_connect() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, user_id, created_at, expires_at),
        )
        conn.commit()
    return token


def get_user_by_token(token: Optional[str]):
    if not token:
        return None
    with db_connect() as conn:
        row = conn.execute(
            """
            SELECT u.* FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ? AND s.expires_at > ?
            """,
            (token, now_iso()),
        ).fetchone()
        return row


def current_user(x_session_token: Optional[str] = Header(default=None, alias="X-Session-Token")):
    user = get_user_by_token(x_session_token)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user


def sanitize_email(email: str) -> str:
    return email.strip().lower()


def record_activity(user_id: int, event_type: str, payload: Optional[dict] = None):
    payload = payload or {}
    today = dt.datetime.utcnow().date().isoformat()
    created = now_iso()
    with db_connect() as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            return

        updates = {
            "last_activity_date": today,
            "last_activity_at": created,
        }

        if user["last_activity_date"] == today:
            updates["streak_days"] = user["streak_days"]
        else:
            if user["last_activity_date"]:
                last_date = dt.date.fromisoformat(user["last_activity_date"])
                delta = (dt.date.fromisoformat(today) - last_date).days
                if delta == 1:
                    updates["streak_days"] = user["streak_days"] + 1
                else:
                    updates["streak_days"] = 1
            else:
                updates["streak_days"] = 1

        if event_type == "grammar_attempt":
            updates["grammar_attempts"] = user["grammar_attempts"] + 1
            updates["grammar_checks"] = user["grammar_checks"] + 1
        elif event_type == "lesson_view":
            updates["lessons_viewed"] = user["lessons_viewed"] + 1
        elif event_type == "vocab_word_add":
            updates["vocab_words_added"] = user["vocab_words_added"] + 1
        elif event_type == "conversation_message":
            updates["conversation_messages"] = user["conversation_messages"] + 1
        elif event_type == "test_completed":
            updates["tests_taken"] = user["tests_taken"] + 1
            if payload.get("level"):
                updates["current_level"] = payload["level"]

        set_clause = ", ".join([f"{key} = ?" for key in updates.keys()])
        values = list(updates.values()) + [user_id]
        conn.execute(f"UPDATE users SET {set_clause} WHERE id = ?", values)
        conn.execute(
            "INSERT INTO activities (user_id, event_type, payload, created_at) VALUES (?, ?, ?, ?)",
            (user_id, event_type, json.dumps(payload), created),
        )

        if event_type == "test_completed" and payload.get("level"):
            conn.execute(
                "INSERT INTO level_history (user_id, level, score, created_at) VALUES (?, ?, ?, ?)",
                (user_id, payload.get("level"), payload.get("score"), created),
            )

        conn.commit()


def get_progress_summary(user_id: int):
    with db_connect() as conn:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        activities = conn.execute(
            "SELECT event_type, payload, created_at FROM activities WHERE user_id = ? ORDER BY id DESC LIMIT 10",
            (user_id,),
        ).fetchall()
        all_activities = conn.execute(
            "SELECT event_type, payload, created_at FROM activities WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        level_history = conn.execute(
            "SELECT level, score, created_at FROM level_history WHERE user_id = ? ORDER BY id DESC LIMIT 10",
            (user_id,),
        ).fetchall()

    grammar_attempts = []
    corrected_attempts = 0
    rule_counts = {}
    daily_counts = {}

    for row in all_activities:
        created_day = row["created_at"][:10]
        daily_counts[created_day] = daily_counts.get(created_day, 0) + 1

        if row["event_type"] != "grammar_attempt":
            continue

        payload = json.loads(row["payload"] or "{}")
        grammar_attempts.append(payload)
        if not payload.get("changed", False):
            corrected_attempts += 1
        else:
            rule = payload.get("rule") or "general"
            rule_counts[rule] = rule_counts.get(rule, 0) + 1

    recent_days = []
    today = dt.datetime.utcnow().date()
    for offset in range(6, -1, -1):
        day = (today - dt.timedelta(days=offset)).isoformat()
        recent_days.append({"date": day, "count": daily_counts.get(day, 0)})

    weak_topics = sorted(rule_counts.items(), key=lambda item: item[1], reverse=True)[:3]
    grammar_accuracy = round((corrected_attempts / len(grammar_attempts)) * 100, 1) if grammar_attempts else 0.0

    return {
        "email": user["email"],
        "current_level": user["current_level"],
        "grammar_attempts": user["grammar_attempts"],
        "grammar_checks": user["grammar_checks"],
        "grammar_accuracy": grammar_accuracy,
        "lessons_viewed": user["lessons_viewed"],
        "vocab_words_added": user["vocab_words_added"],
        "conversation_messages": user["conversation_messages"],
        "tests_taken": user["tests_taken"],
        "streak_days": user["streak_days"],
        "last_activity_at": user["last_activity_at"],
        "weak_topics": [{"topic": topic, "count": count} for topic, count in weak_topics],
        "weekly_activity": recent_days,
        "activities": [dict(row) for row in activities],
        "level_history": [dict(row) for row in level_history],
    }


def detect_grammar_rule(sentence: str) -> str:
    text = sentence.lower()
    if any(marker in text for marker in ["yesterday", "last ", "ago"]):
        return "past_simple"
    if any(marker in text for marker in ["dont", "doesnt", "don't", "doesn't"]):
        return "do_does"
    if re.search(r"\b(she|he|it)\s+\w+\b", text) and not re.search(r"\b(is|was|has|does|did|doesn't|don't|didn't)\b", text):
        return "subject_verb_agreement"
    if "more taller" in text or "more bigger" in text:
        return "comparatives"
    if "don't" in text or "doesn't" in text:
        return "do_does"
    return "general"


def heuristic_correct_sentence(sentence: str, rule: str) -> str:
    corrected = sentence.strip()
    if rule == "past_simple":
        corrected = re.sub(r"\bgo\b", "went", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\bgoes\b", "went", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\bI goed\b", "I went", corrected, flags=re.IGNORECASE)
    elif rule == "do_does":
        corrected = re.sub(r"\bI\s+doesn'?t\b", "I don't", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\bI\s+dont\b", "I don't", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\b(you|we|they)\s+doesn'?t\b", r"\1 don't", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\b(you|we|they)\s+dont\b", r"\1 don't", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\b(he|she|it)\s+don'?t\b", r"\1 doesn't", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\b(he|she|it)\s+dont\b", r"\1 doesn't", corrected, flags=re.IGNORECASE)
    elif rule == "subject_verb_agreement":
        corrected = re.sub(r"\bgo\b", "goes", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\bwork\b", "works", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\bHe don\'t\b", "He doesn't", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\bShe don\'t\b", "She doesn't", corrected, flags=re.IGNORECASE)
        corrected = re.sub(r"\bIt don\'t\b", "It doesn't", corrected, flags=re.IGNORECASE)
    elif rule == "comparatives":
        corrected = corrected.replace("more taller", "taller").replace("more bigger", "bigger")

    if corrected and corrected[-1] not in ".!?":
        corrected += "."
    return corrected


def strict_grammar_correction(sentence: str, rule: str) -> str:
    if rule in {"past_simple", "do_does", "subject_verb_agreement", "comparatives"}:
        return heuristic_correct_sentence(sentence, rule)
    return ""


def extract_leading_pronoun(sentence: str) -> str:
    match = re.match(r"^\s*(i|you|he|she|it|we|they)\b", sentence.strip(), flags=re.IGNORECASE)
    return match.group(1).lower() if match else ""


def preserve_subject(original: str, corrected: str) -> bool:
    original_subject = extract_leading_pronoun(original)
    corrected_subject = extract_leading_pronoun(corrected)
    if original_subject and corrected_subject and original_subject != corrected_subject:
        return False
    return True


def clean_model_sentence(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^(the corrected sentence is:|correct sentence:|the sentence is:|the sentence should be corrected to read:|here's the improved version:|here's the better version:)", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = re.sub(r"^(improved:|improvement:)", "", cleaned, flags=re.IGNORECASE).strip()
    cleaned = cleaned.strip('"')
    return cleaned


def build_explanation(rule: str, corrected: str, language: str) -> str:
    if language == "tr":
        if rule == "past_simple":
            return (
                "'yesterday', 'last week' veya 'ago' gibi ifadeler geçmişte bitmiş bir eylemi gösterir. "
                "Bu yüzden fiili past simple formuna çevirdik.\n"
                f"Doğru cümle: {corrected}"
            )
        if rule == "subject_verb_agreement":
            return (
                "Özne tekil olduğu için fiil de tekil forma uygun olmalı. She/He/It ile present simple'da "
                "doğru yardımcı fiil veya fiil çekimi kullanılmalıdır.\n"
                f"Doğru cümle: {corrected}"
            )
        if rule == "comparatives":
            return (
                "'more taller' gibi çift karşılaştırma yapılmaz. Ya 'taller' ya da 'more + adjective' kullanılır.\n"
                f"Doğru cümle: {corrected}"
            )
        return f"Cümleyi daha doğal ve doğru hale getirdim.\nDoğru cümle: {corrected}"

    if rule == "past_simple":
        return (
            "Words like 'yesterday', 'last week', and 'ago' show a finished action in the past. "
            "That is why we use the past simple form.\n"
            f"Correct sentence: {corrected}"
        )
    if rule == "subject_verb_agreement":
        return (
            "The subject is singular, so the verb form must match it. With he/she/it, use the correct present simple form.\n"
            f"Correct sentence: {corrected}"
        )
    if rule == "comparatives":
        return (
            "We do not stack comparative forms like 'more taller'. Use either 'taller' or 'more + adjective'.\n"
            f"Correct sentence: {corrected}"
        )
    return f"I corrected the sentence to make it more natural and grammatically accurate.\nCorrect sentence: {corrected}"


def build_grammar_lesson(rule: str, corrected: str, language: str) -> str:
    if language == "tr":
        if rule == "past_simple":
            return (
                "Konu: Past Simple\n"
                "Kural: Geçmişte biten eylemler için past simple kullanılır.\n"
                f"Örnekler:\n- {corrected}\n- I visited my friend yesterday.\n"
                "Sık hata: Yesterday ile geniş zaman kullanmak.\n"
                "Türkçe not: yesterday, last week, ago gibi ifadeler geçmiş zamanı anlatır."
            )
        if rule == "subject_verb_agreement":
            return (
                "Konu: Subject-Verb Agreement\n"
                "Kural: Özne tekilse fiil de tekil yapıya uymalıdır.\n"
                f"Örnekler:\n- {corrected}\n- She works every day.\n"
                "Sık hata: She/He/It ile yanlış fiil formu kullanmak.\n"
                "Türkçe not: Özne ve fiil uyumu cümlenin temel kurallarından biridir."
            )
        if rule == "comparatives":
            return (
                "Konu: Comparatives\n"
                "Kural: Karşılaştırmada ya '-er' eki ya da 'more + adjective' kullanılır, ikisi birlikte kullanılmaz.\n"
                f"Örnekler:\n- {corrected}\n- This book is more interesting than that one.\n"
                "Sık hata: 'more taller' gibi çift karşılaştırma yapmak.\n"
                "Türkçe not: Tek heceli sıfatlarda çoğunlukla '-er' kullanılır."
            )
        return (
            "Konu: General Correction\n"
            "Kural: Cümleyi bağlama göre daha doğal hale getiririz.\n"
            f"Örnekler:\n- {corrected}\n- I study English every day.\n"
            "Sık hata: Cümle yapısında zaman uyumunu kaçırmak.\n"
            "Türkçe not: Bağlama göre zaman ve fiil formu seçilir."
        )

    if rule == "past_simple":
        return (
            "Topic: Past Simple\n"
            "Rule: Use the past simple for finished actions in the past.\n"
            f"Examples:\n- {corrected}\n- I visited my friend yesterday.\n"
            "Common mistake: Using the present form with past time markers.\n"
            "English note: Yesterday, last week, and ago signal past simple."
        )
    if rule == "subject_verb_agreement":
        return (
            "Topic: Subject-Verb Agreement\n"
            "Rule: A singular subject needs a matching singular verb form.\n"
            f"Examples:\n- {corrected}\n- She works every day.\n"
            "Common mistake: Using the wrong verb form with he/she/it.\n"
            "English note: Subject and verb must agree in number."
        )
    if rule == "comparatives":
        return (
            "Topic: Comparatives\n"
            "Rule: Use either an -er form or 'more + adjective', not both together.\n"
            f"Examples:\n- {corrected}\n- This book is more interesting than that one.\n"
            "Common mistake: Saying 'more taller'.\n"
            "English note: Short adjectives often take -er."
        )
    return (
        "Topic: General Grammar\n"
        "Rule: Use the sentence pattern that best fits the meaning and tense.\n"
        f"Examples:\n- {corrected}\n- I study English every day.\n"
        "Common mistake: Mixing tense and verb form.\n"
        "English note: Context decides the correct form."
    )


tokenizer = None
model = None
device = None


@app.on_event("startup")
def load_model():
    init_db()
    global tokenizer, model, device
    print("Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, local_files_only=True)
    tokenizer.pad_token = tokenizer.eos_token

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    print(f"Using device: {device}")

    print("Loading base model...")
    base = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.bfloat16,
        device_map=device,
        local_files_only=True,
    )

    print("Loading LoRA adapter...")
    model = PeftModel.from_pretrained(base, ADAPTER_PATH, local_files_only=True)
    model.eval()
    print("Model loaded successfully!")


app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    with open("static/index.html", "r") as f:
        return f.read()


@app.post("/api/auth/register")
def register(req: AuthRequest):
    email = sanitize_email(req.email)
    password = req.password.strip()
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password are required")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    salt, password_hash = hash_password(password)
    created_at = now_iso()

    try:
        with db_connect() as conn:
            cursor = conn.execute(
                "INSERT INTO users (email, password_salt, password_hash, created_at, last_login_at) VALUES (?, ?, ?, ?, ?)",
                (email, salt, password_hash, created_at, created_at),
            )
            user_id = cursor.lastrowid
            conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="This email is already registered")

    token = create_session(user_id)
    record_activity(user_id, "auth_register", {})
    return {"token": token, "user": {"email": email, "current_level": "B1"}, "progress": get_progress_summary(user_id)}


@app.post("/api/auth/login")
def login(req: AuthRequest):
    email = sanitize_email(req.email)
    password = req.password.strip()

    with db_connect() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user or not verify_password(password, user["password_salt"], user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")

        conn.execute(
            "UPDATE users SET last_login_at = ? WHERE id = ?",
            (now_iso(), user["id"]),
        )
        conn.commit()

    token = create_session(user["id"])
    record_activity(user["id"], "auth_login", {})
    return {"token": token, "user": {"email": email, "current_level": user["current_level"]}, "progress": get_progress_summary(user["id"])}


@app.get("/api/auth/me")
def auth_me(user=Depends(current_user)):
    return {"user": {"email": user["email"], "current_level": user["current_level"]}, "progress": get_progress_summary(user["id"])}


@app.post("/api/auth/logout")
def logout(user=Depends(current_user), x_session_token: Optional[str] = Header(default=None, alias="X-Session-Token")):
    with db_connect() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (x_session_token,))
        conn.commit()
    return {"ok": True}


@app.get("/api/progress")
def get_progress(user=Depends(current_user)):
    return get_progress_summary(user["id"])


@app.post("/api/progress/event")
def progress_event(req: ActivityRequest, user=Depends(current_user)):
    record_activity(user["id"], req.event_type, req.payload)
    return {"ok": True, "progress": get_progress_summary(user["id"])}


def get_system_prompt(mode, level):
    base_prompt = MODE_PROMPTS.get(mode, MODE_PROMPTS["conversation"])
    level_mod = LEVEL_MODIFIERS.get(level, "")
    if level_mod:
        base_prompt += f"\n\nCurrent student level: {level}. {level_mod}"
    return base_prompt


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest, user=Depends(current_user)):
    system_prompt = get_system_prompt(req.mode, req.level)
    messages = [{"role": "system", "content": system_prompt}]

    if req.summary and req.summary.strip():
        messages.append({
            "role": "system",
            "content": f"Conversation summary so far:\n{req.summary.strip()}"
        })

    for item in req.history[-10:]:
        messages.append({"role": "user", "content": item["user"]})
        messages.append({"role": "assistant", "content": item["bot"]})

    messages.append({"role": "user", "content": req.message})

    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt").to(device)
    input_len = inputs["input_ids"].shape[1]

    start_time = time.time()
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=128,
            temperature=0.7,
            top_p=0.9,
            do_sample=True,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )
    gen_time = time.time() - start_time

    generated_tokens = outputs.shape[1] - input_len
    tokens_per_second = generated_tokens / gen_time if gen_time > 0 else 0

    generated_ids = outputs[0][input_len:]
    response_text = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

    response = ChatResponse(
        response=response_text,
        tokens_per_second=round(tokens_per_second, 1),
        generated_tokens=generated_tokens,
        generation_time=round(gen_time, 2),
    )

    record_activity(user["id"], "conversation_message", {"mode": req.mode, "level": req.level})
    return response


@app.post("/api/grammar_correct")
def grammar_correct(req: ChatRequest, user=Depends(current_user)):
    user_sentence = req.message.strip()
    language = (req.language or "tr").lower()
    use_turkish = language != "en"
    output_language = "tr" if use_turkish else "en"
    rule = detect_grammar_rule(user_sentence)
    
    # First, get correction from model
    grammar_prompt = (
        f"Correct this English sentence for grammar errors. "
        f"Preserve the original subject and meaning. Do not change the subject unless it is necessary for grammar. "
        f"Only output the corrected sentence, nothing else.\n"
        f"Sentence: {user_sentence}\n"
        f"Corrected:"
    )
    
    messages = [{"role": "user", "content": grammar_prompt}]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt").to(device)
    
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=64,
            temperature=0.3,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )
    
    generated_ids = outputs[0][inputs["input_ids"].shape[1]:]
    corrected = clean_model_sentence(tokenizer.decode(generated_ids, skip_special_tokens=True))

    strict_corrected = strict_grammar_correction(user_sentence, rule)
    
    if not corrected or len(corrected) < 2:
        corrected = strict_corrected or heuristic_correct_sentence(user_sentence, rule)

    bad_output_markers = ["already correctly formatted", "grammar errors", "the sentence is already", "free of grammar errors"]
    if any(marker in corrected.lower() for marker in bad_output_markers):
        corrected = strict_corrected or heuristic_correct_sentence(user_sentence, rule)

    if strict_corrected:
        corrected = strict_corrected
    elif not preserve_subject(user_sentence, corrected):
        corrected = heuristic_correct_sentence(user_sentence, rule)

    if rule == "past_simple" and "went" not in corrected.lower():
        corrected = heuristic_correct_sentence(user_sentence, rule)

    explanation_raw = build_explanation(rule, corrected, output_language)
    better_version = corrected
    grammar_lesson = build_grammar_lesson(rule, corrected, output_language)
    
    # Format exactly as requested
    formatted_response = f"""Your sentence:
{user_sentence}

Correct sentence:
{corrected}

Explanation:
{explanation_raw}

Better version:
{better_version}

Grammar lesson:
{grammar_lesson}"""
    
    record_activity(user["id"], "grammar_attempt", {
        "rule": rule,
        "language": output_language,
        "changed": corrected.strip().lower() != user_sentence.strip().lower(),
    })
    return {"formatted_response": formatted_response}


@app.post("/api/generate_vocabulary")
def generate_vocabulary():
    """Generate 5 random English words with definitions, Turkish translations, and example sentences."""
    vocab_prompt = (
        "Generate 5 useful English words for Turkish learners. For each word, provide:\n"
        "1. English word\n"
        "2. Simple English definition\n"
        "3. Turkish translation\n"
        "4. Example sentence\n"
        "\n"
        "Format each word as:\n"
        "WORD: [english word]\n"
        "DEFINITION: [simple definition]\n"
        "TURKISH: [turkish translation]\n"
        "EXAMPLE: [example sentence]\n"
        "\n"
        "Make sure the words are practical and commonly used."
    )
    
    messages = [{"role": "user", "content": vocab_prompt}]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt").to(device)
    
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=512,
            temperature=0.7,
            top_p=0.9,
            do_sample=True,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )
    
    generated_ids = outputs[0][inputs["input_ids"].shape[1]:]
    response_text = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()
    
    # Parse the response into structured format
    words = []
    current_word = {}
    lines = response_text.split('\n')
    
    for line in lines:
        line = line.strip()
        if line.startswith('WORD:'):
            if current_word.get('word'):
                words.append(current_word)
            current_word = {'word': line.replace('WORD:', '').strip()}
        elif line.startswith('DEFINITION:'):
            current_word['definition'] = line.replace('DEFINITION:', '').strip()
        elif line.startswith('TURKISH:'):
            current_word['turkish'] = line.replace('TURKISH:', '').strip()
        elif line.startswith('EXAMPLE:'):
            current_word['example'] = line.replace('EXAMPLE:', '').strip()
    
    # Add the last word
    if current_word.get('word'):
        words.append(current_word)
    
    # Ensure we have at least some words
    if not words:
        # Fallback to some default words
        words = [
            {
                "word": "ubiquitous",
                "definition": "found everywhere",
                "turkish": "her yerde bulunan",
                "example": "Smartphones are ubiquitous in modern life."
            },
            {
                "word": "serendipity",
                "definition": "finding something good without looking for it",
                "turkish": "felaket entdeckt",
                "example": "Finding that dollar was pure serendipity."
            }
        ]
    
    return {"words": words[:5]}  # Return max 5 words


@app.post("/api/grammar")
def grammar_check(req: ChatRequest):
    user_sentence = req.message

    grammar_prompt = (
        f"Correct this English sentence. Only output the corrected sentence, nothing else.\n"
        f"Sentence: {user_sentence}\n"
        f"Corrected:"
    )

    messages = [{"role": "user", "content": grammar_prompt}]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt").to(device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=64,
            temperature=0.3,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )

    generated_ids = outputs[0][inputs["input_ids"].shape[1]:]
    corrected = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

    if not corrected or len(corrected) < 3:
        corrected = user_sentence

    return {
        "your_sentence": user_sentence,
        "correctSentence": corrected,
        "explanation": f"Bu cümledeki gramer hatası düzeltildi. Doğru form: \"{corrected}\"",
        "betterVersion": corrected,
    }


@app.get("/api/test")
def get_test():
    return PLACEMENT_TEST_QUESTIONS


@app.post("/api/test/submit")
def submit_test(req: TestRequest, user=Depends(current_user)):
    correct = 0
    level_scores = {"A1": 0, "A2": 0, "B1": 0, "B2": 0, "C1": 0}
    level_totals = {"A1": 0, "A2": 0, "B1": 0, "B2": 0, "C1": 0}

    for i, answer in enumerate(req.answers):
        if i >= len(PLACEMENT_TEST_QUESTIONS):
            break
        q = PLACEMENT_TEST_QUESTIONS[i]
        level_totals[q["level"]] += 1
        if answer == q["answer"]:
            correct += 1
            level_scores[q["level"]] += 1

    score = correct / len(PLACEMENT_TEST_QUESTIONS) * 100

    if level_scores["C1"] >= 3:
        recommended_level = "C1"
    elif level_scores["B2"] >= 3:
        recommended_level = "B2"
    elif level_scores["B1"] >= 3:
        recommended_level = "B1"
    elif level_scores["A2"] >= 3:
        recommended_level = "A2"
    else:
        recommended_level = "A1"

    record_activity(user["id"], "test_completed", {"level": recommended_level, "score": round(score, 1)})

    return {
        "score": round(score, 1),
        "correct": correct,
        "total": len(PLACEMENT_TEST_QUESTIONS),
        "recommended_level": recommended_level,
        "level_scores": level_scores,
        "level_totals": level_totals,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
