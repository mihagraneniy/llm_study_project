"""Поддельный API для офлайн-демо и тестов: имитирует ответы и сбои модели без сети.

Подменяет client._call_api (один HTTP-запрос), поэтому retry, repair и цепочка
работают по-настоящему — фальшивый только сам ответ сервера.
"""
import json
from typing import Union

from pydantic import BaseModel

Reply = Union[str, BaseException]

VALID_RESPONSES: dict[str, str] = {
    "MeaningExtraction": json.dumps({
        "main_topic": "двойное списание за подписку",
        "user_goal": "вернуть лишние деньги",
        "important_details": ["списали дважды", "одна подписка", "требует немедленно"],
        "emotion": "раздражение",
    }, ensure_ascii=False),
    "ChainClassification": json.dumps({
        "category": "complaint", "intent": "refund_request", "reason": "претензия к оплате",
    }, ensure_ascii=False),
    "StructuredFields": json.dumps({
        "summary": "Клиент жалуется на двойное списание и требует возврат.",
        "sentiment": "negative",
        "urgency": "high",
        "key_points": ["Списание прошло дважды", "Подписка одна", "Нужен возврат"],
        "required_actions": ["оформить возврат", "извиниться"],
    }, ensure_ascii=False),
    "GeneratedResponse": json.dumps({
        "response": "Приносим извинения за двойное списание. Возврат второй суммы уже оформлен.",
    }, ensure_ascii=False),
    "SelfCheckResult": json.dumps({
        "contradicts_input": False, "contradictions": [], "missing_details": [],
        "passed": True, "comment": "Ответ соответствует обращению.",
    }, ensure_ascii=False),
}


class FakeAPI:
    """Вызываемый объект с сигнатурой client._call_api.

    script — очередь ответов по имени схемы: сначала отдаются они, потом валидный ответ.
    always — ответ (или исключение), который отдаётся на каждый вызов этой схемы.
    """

    def __init__(
        self,
        script: dict[str, list[Reply]] | None = None,
        always: dict[str, Reply] | None = None,
    ) -> None:
        self.script = {name: list(replies) for name, replies in (script or {}).items()}
        self.always = dict(always or {})
        self.calls: list[str] = []

    def __call__(self, system_prompt: str, user_prompt: str, schema: type[BaseModel]) -> str:
        name = schema.__name__
        self.calls.append(name)
        if name in self.always:
            reply = self.always[name]
        elif self.script.get(name):
            reply = self.script[name].pop(0)
        else:
            reply = VALID_RESPONSES[name]
        if isinstance(reply, BaseException):
            raise reply
        return reply
