"""Сравнить два режима Ollama на одинаковых брифах и сохранить первичные ответы."""

import argparse
import csv
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from gameai.config import BASE_SEED, BRIEFS_PATH, MODEL, OLLAMA_URL, OPTIONS, PROMPT_PATH, ROOT, SCHEMA_PATH
from gameai.generator import generate, request_json, validate_answer


def main():
    """Выполнить один парный эксперимент. Аргумент limit служит для короткого запуска."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=OLLAMA_URL, help="Адрес Ollama")
    parser.add_argument("--model", default=MODEL, help="Имя установленной модели")
    parser.add_argument("--seed", type=int, default=BASE_SEED, help="Начальное значение seed")
    parser.add_argument("--limit", type=int, default=50, help="Количество брифов, от 1 до 50")
    parser.add_argument("--output", type=Path, help="Путь к новому JSON-журналу")
    args = parser.parse_args()
    with BRIEFS_PATH.open(encoding="utf-8", newline="") as stream:
        briefs = list(csv.DictReader(stream))
    if not 1 <= args.limit <= len(briefs):
        parser.error(f"--limit должен быть от 1 до {len(briefs)}")

    started = datetime.now(timezone.utc)
    out = args.output or ROOT / "results" / "runs" / f"{started:%Y%m%dT%H%M%SZ}.json"
    if out.exists():
        parser.error(f"Файл уже существует: {out}")
    version = request_json(args.url, "/api/version")["version"]
    models = request_json(args.url, "/api/tags")["models"]
    model_info = next((model for model in models if model["name"] == args.model), None)
    if model_info is None:
        parser.error(f"Модель {args.model} отсутствует в Ollama. Сначала выполните ollama pull.")

    samples = []
    for index, brief in enumerate(briefs[: args.limit]):
        seed = args.seed + index
        # Чередование порядка уменьшает влияние первого обращения на время двух режимов.
        order = ("prompt", "schema") if index % 2 == 0 else ("schema", "prompt")
        pair = {}
        for mode in order:
            start = perf_counter()
            raw, reason = generate(args.url, args.model, brief, seed, constrained=mode == "schema")
            duration = round(perf_counter() - start, 3)
            status, error, _ = validate_answer(raw, brief["category"])
            pair[mode] = {"raw": raw, "stop": reason, "status": status, "error": error, "seconds": duration}
        samples.append({**brief, "seed": seed, "answers": pair})
        print(
            f"{brief['id']}/{args.limit:02} prompt={pair['prompt']['status']} schema={pair['schema']['status']}",
            flush=True,
        )

    # Журнал записывается только после полного прогона и защищён от перезаписи.
    inputs = (BRIEFS_PATH, SCHEMA_PATH, PROMPT_PATH)
    record = {
        "started_utc": started.isoformat(),
        "model": args.model,
        "digest": model_info["digest"],
        "ollama_version": version,
        "python_version": platform.python_version(),
        "base_seed": args.seed,
        "options": OPTIONS,
        "input_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
        "samples": samples,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(f"Journal: {out}")


if __name__ == "__main__":
    main()
