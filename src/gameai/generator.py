"""Запрос Ollama и проверка неизменённого текста ответа."""

import json
from urllib.request import Request, urlopen

from jsonschema import Draft202012Validator

from gameai.config import OPTIONS, PROMPT_PATH, SCHEMA_PATH

SCHEMA_TEXT = SCHEMA_PATH.read_text(encoding="utf-8")
SCHEMA = json.loads(SCHEMA_TEXT)
VALIDATOR = Draft202012Validator(SCHEMA)
PROMPT = PROMPT_PATH.read_text(encoding="utf-8").strip()


def request_json(endpoint, path, body=None):
    """Отправить запрос к локальному HTTP API и разобрать его транспортный JSON."""
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    request = Request(endpoint.rstrip("/") + path, data=data, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=120) as response:
        return json.load(response)


def generate(endpoint, model, brief, seed, constrained, feedback=None):
    """Получить ответ по брифу, при повторе передать причину отклонения."""
    user_text = f"Категория: {brief['category']}\nЗадание: {brief['brief']}\nСхема:\n{SCHEMA_TEXT}"
    if feedback:
        user_text += f"\nПовторная попытка. Причина отклонения: {feedback}\nИсправь причину, сохрани назначение."
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": user_text}],
        "stream": False,
        "options": {**OPTIONS, "seed": seed},
    }
    # Промпт одинаков в обоих режимах. Поле format включает ограничения при выдаче токенов.
    if constrained:
        payload["format"] = SCHEMA
    answer = request_json(endpoint, "/api/chat", payload)
    return answer["message"]["content"], answer.get("done_reason")


def reject_constant(token):
    """Отклонить NaN и Infinity, которые Python обычно допускает сверх стандарта JSON."""
    raise ValueError(f"Недопустимая константа: {token}")


def unique_keys(pairs):
    """Отклонить повторяющийся ключ до преобразования объекта в словарь."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Повтор ключа: {key}")
        result[key] = value
    return result


def validate_answer(raw, category):
    """Различить ошибку разбора, нарушение схемы и несовпадение категории."""
    try:
        item = json.loads(raw, object_pairs_hook=unique_keys, parse_constant=reject_constant)
    except ValueError as error:
        return "invalid_json", str(error), None

    error = next(VALIDATOR.iter_errors(item), None)
    if error is not None:
        location = ".".join(map(str, error.path)) or "$"
        return "invalid_schema", f"{location}: {error.message}", None
    if item["category"] != category:
        return "wrong_category", f"Ожидалось {category}, получено {item['category']}", None
    return "valid", None, item
