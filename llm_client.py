# llm_client.py
import json
import os
from dotenv import load_dotenv
from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole

from prompts import SYSTEM_PROMPT, RESPONSE_SCHEMA, build_user_prompt

load_dotenv()

def _make_client() -> GigaChat:
    return GigaChat(
        credentials=os.environ["GIGACHAT_CREDENTIALS"],
        scope=os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS"),
        base_url="https://api.giga.chat/v1",
        model=os.getenv("GIGACHAT_MODEL", "GigaChat-2-Max"),
        verify_ssl_certs=False,  # см. примечание про сертификаты ниже
    )

def analyze_text(text: str) -> dict:
    """Возвращает dict с summary, key_points, response."""
    client = _make_client()
    chat = Chat(
        model=os.getenv("GIGACHAT_MODEL", "GigaChat-2-Max"),
        messages=[
            Messages(role=MessagesRole.SYSTEM, content=SYSTEM_PROMPT),
            Messages(role=MessagesRole.USER, content=build_user_prompt(text)),
        ],
        response_format={
            "type": "json_schema",
            "schema": RESPONSE_SCHEMA,
            "strict": True,
        },
    )
    response = client.chat(chat)
    content = response.choices[0].message.content
    return json.loads(content)