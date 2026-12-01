"""Повторить запросы только для карточек, отсутствующих в строгом каталоге."""

import argparse
import hashlib
import json
from pathlib import Path

from gameai.config import BRIEFS_PATH, OLLAMA_URL, OPTIONS, PROMPT_PATH, ROOT, SCHEMA_PATH
from gameai.generator import generate, request_json, validate_answer
from gameai.metrics import repair_targets, summarize


def main():
    """Выполнить один дополнительный вызов на отсутствующий бриф и записать отдельный журнал."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path, help="Сохранённый журнал первого прогона")
    parser.add_argument("--url", default=OLLAMA_URL, help="Адрес Ollama")
    parser.add_argument("--output", type=Path, required=True, help="Путь к новому JSON-журналу")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Файл уже существует: {args.output}")
    source_data = args.journal.read_bytes()
    source = json.loads(source_data)
    inputs = (BRIEFS_PATH, SCHEMA_PATH, PROMPT_PATH)
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    if source["input_sha256"] != hashes or source["options"] != OPTIONS:
        parser.error("Входные файлы или настройки отличаются от первого прогона.")

    model = source["model"]
    models = request_json(args.url, "/api/tags")["models"]
    if not any(row["name"] == model and row["digest"] == source["digest"] for row in models):
        parser.error("Требуется та же версия модели, что использовалась в первом прогоне.")

    samples = source["samples"]
    _, catalog = summarize(samples)
    attempts = []
    for sample in repair_targets(samples, catalog):
        first = sample["answers"]["schema"]
        # Ошибка формата и повтор названия требуют разных подсказок.
        feedback = first["error"] or f"Название {json.loads(first['raw'])['name']!r} уже занято. Придумай другое."
        seed = sample["seed"] + len(samples)
        raw, reason = generate(args.url, model, sample, seed, constrained=True, feedback=feedback)
        status, error, _ = validate_answer(raw, sample["category"])
        attempts.append(
            {
                "id": sample["id"],
                "seed": seed,
                "feedback": feedback,
                "raw": raw,
                "status": status,
                "stop": reason,
                "error": error,
            }
        )
        print(f"{sample['id']} repair={status}", flush=True)

    # Повторные запросы сохраняются отдельно. Статистика первых ответов остаётся проверяемой.
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(
            {"source_sha256": hashlib.sha256(source_data).hexdigest(), "attempts": attempts},
            stream,
            ensure_ascii=False,
            indent=2,
        )
        stream.write("\n")


if __name__ == "__main__":
    main()
