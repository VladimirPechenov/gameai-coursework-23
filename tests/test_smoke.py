"""Контракт API, строгая валидация, показатели и редакторская выгрузка без Ollama."""

import json

import pytest

from gameai import generator
from gameai.metrics import apply_review, merge_repairs, summarize

ITEM = {
    "name": "Камышовый маячок",
    "category": "tool",
    "description": "На медной дужке держится прозрачный плафон из плавленой соли.",
    "effect": "Ставит световую метку на выбранной клетке карты.",
}
RAW = json.dumps(ITEM, ensure_ascii=False)


@pytest.mark.parametrize(
    ("raw", "status"),
    [
        (RAW, "valid"),
        (f"```json\n{RAW}\n```", "invalid_json"),
        ('{"name":"a","name":"b"}', "invalid_json"),
        ('{"extra":NaN}', "invalid_json"),
        ("[]", "invalid_schema"),
        (json.dumps({**ITEM, "extra": True}), "invalid_schema"),
        (json.dumps({**ITEM, "description": "   " * 20}), "invalid_schema"),
        (json.dumps({**ITEM, "effect": "коротко"}), "invalid_schema"),
        (json.dumps({**ITEM, "category": "relic"}), "wrong_category"),
    ],
)
def test_validate_answer(raw, status):
    """Проверить разные причины отклонения неизменённого текста."""
    assert generator.validate_answer(raw, "tool")[0] == status


def test_request_differs_only_by_format(monkeypatch):
    """Сравнение сохраняет бриф, промпт и настройки генерации неизменными."""
    payloads = []

    def recording_stub(endpoint, path, body):
        assert (endpoint, path) == ("http://localhost:11434", "/api/chat")
        payloads.append(body)
        return {"message": {"content": RAW}, "done_reason": "stop"}

    monkeypatch.setattr(generator, "request_json", recording_stub)
    brief = {"category": "tool", "brief": "Фонарь в тумане"}
    for constrained in (False, True):
        assert generator.generate("http://localhost:11434", "test", brief, 23, constrained) == (RAW, "stop")
    assert payloads[1].pop("format") == generator.SCHEMA
    assert payloads[0] == payloads[1]
    assert payloads[0]["options"]["seed"] == 23
    assert generator.SCHEMA_TEXT in payloads[0]["messages"][1]["content"]


def test_metrics_and_review_use_all_briefs():
    """Дубль учитывается в валидности ответа, но в каталог попадает один раз."""
    answers = {
        "prompt": {"raw": f"```json\n{RAW}\n```", "status": "invalid_json"},
        "schema": {"raw": RAW, "status": "valid"},
    }
    duplicate = json.dumps({**ITEM, "name": "  КАМЫШОВЫЙ   МАЯЧОК "})
    samples = [
        {"id": "01", "category": "tool", "answers": answers},
        {
            "id": "02",
            "category": "tool",
            "answers": {**answers, "schema": {"raw": duplicate, "status": "valid"}},
        },
    ]
    metrics, catalog = summarize(samples)
    assert metrics["prompt"]["parsed_json"] == 0
    assert metrics["schema"]["unique_names"] == len(catalog) == 1
    assert metrics["schema"]["valid_pct"] == 100
    review = [{"id": "01", "name": ITEM["name"], "style": "1", "fit": "1", "language": "1", "note": "Принято"}]
    stats, accepted = apply_review(catalog, review, total=2)
    assert stats["accepted_pct"] == 50
    assert accepted == catalog

    with pytest.raises(ValueError, match="по одной строке"):
        apply_review(catalog, review * 2, total=2)


def test_review_decline_keeps_source_card():
    """Непринятая карточка остаётся в исходном каталоге для разбора."""
    catalog = [{"id": "01", "item": ITEM}]
    review = [{"id": "01", "name": ITEM["name"], "style": "0", "fit": "1", "language": "1", "note": "Нарушен стиль"}]
    stats, accepted = apply_review(catalog, review, total=1)
    assert not accepted
    assert stats["failed_criteria"] == {"style": 1, "fit": 0, "language": 0}
    assert catalog[0]["item"] == ITEM


def test_merge_repairs_checks_status_and_unique_name():
    """В каталог попадает только новый валидный ответ на отсутствующий бриф."""
    samples = [{"id": "01", "category": "tool"}, {"id": "02", "category": "tool"}]
    catalog = [{"id": "01", "item": ITEM}]
    duplicate = {"id": "02", "raw": RAW, "status": "valid"}
    assert merge_repairs(samples, catalog, [duplicate]) == catalog

    replacement = {**ITEM, "name": "Штормовой фонарь"}
    repaired = {**duplicate, "raw": json.dumps(replacement)}
    assert merge_repairs(samples, catalog, [repaired])[-1] == {"id": "02", "item": replacement}
    with pytest.raises(ValueError, match="статус повтора"):
        merge_repairs(samples, catalog, [{**repaired, "status": "invalid_json"}])
