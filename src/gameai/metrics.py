"""Повторная проверка журнала, подсчёт метрик и применение редакторской оценки."""

import unicodedata
from collections import Counter

from gameai.generator import validate_answer

MODES = ("prompt", "schema")
CRITERIA = ("style", "fit", "language")


def name_key(name):
    """Свести написания с разным регистром, пробелами и буквой ё к ключу сравнения."""
    normalized = unicodedata.normalize("NFKC", name).casefold().replace("ё", "е")
    return " ".join(normalized.split())


def summarize(samples):
    """Пересчитать статусы из исходного текста. Вернуть метрики и структурный каталог."""
    if not samples or len({sample["id"] for sample in samples}) != len(samples):
        raise ValueError("Ожидаются непустой журнал и уникальные идентификаторы брифов.")

    count = len(samples)
    summary = {}
    catalog = []
    for mode in MODES:
        statuses, names = Counter(), set()
        for sample in samples:
            answer = sample["answers"][mode]
            status, _, item = validate_answer(answer["raw"], sample["category"])
            if answer["status"] != status:
                raise ValueError(f"{sample['id']} ({mode}): статус в журнале расходится с проверкой.")
            statuses[status] += 1
            if item is not None:
                key = name_key(item["name"])
                if mode == "schema" and key not in names:
                    catalog.append({"id": sample["id"], "item": item})
                names.add(key)

        # wrong_category уже проходит схему, но нарушает соответствие входному брифу.
        parsed = count - statuses["invalid_json"]
        schema_valid = parsed - statuses["invalid_schema"]
        summary[mode] = {
            "total": count,
            "parsed_json": parsed,
            "schema_valid": schema_valid,
            "valid": statuses["valid"],
            "valid_pct": round(100 * statuses["valid"] / count, 2),
            "wrong_category": statuses["wrong_category"],
            "unique_names": len(names),
        }

    return summary, catalog


def repair_targets(samples, catalog):
    """Выбрать брифы без карточки после проверки формата или удаления дубля."""
    existing_ids = {entry["id"] for entry in catalog}
    return [sample for sample in samples if sample["id"] not in existing_ids]


def merge_repairs(samples, catalog, repairs):
    """Зачесть по одной фактической попытке для каждого отсутствующего брифа."""
    targets = repair_targets(samples, catalog)
    if [row["id"] for row in repairs] != [sample["id"] for sample in targets]:
        raise ValueError("Повторные попытки должны соответствовать отсутствующим карточкам по порядку.")
    combined = list(catalog)
    names = {name_key(entry["item"]["name"]) for entry in catalog}
    for sample, repair in zip(targets, repairs, strict=True):
        status, _, item = validate_answer(repair["raw"], sample["category"])
        if status != repair["status"]:
            raise ValueError(f"{sample['id']}: статус повтора в журнале расходится с проверкой.")
        if item is not None and name_key(item["name"]) not in names:
            names.add(name_key(item["name"]))
            combined.append({"id": sample["id"], "item": item})
    return sorted(combined, key=lambda entry: entry["id"])


def apply_review(catalog, review, total):
    """Убедиться, что для каждой карточки есть ровно одна оценка, и применить три критерия."""
    rows = {row["id"]: row for row in review}
    if set(rows) != {entry["id"] for entry in catalog} or len(rows) != len(review):
        raise ValueError("Таблица оценки должна содержать по одной строке на карточку каталога.")

    failures = Counter()
    accepted = []
    for entry in catalog:
        row = rows[entry["id"]]
        if row["name"] != entry["item"]["name"] or not row["note"].strip():
            raise ValueError(f"{entry['id']}: проверьте название и заполните замечание.")
        if any(row[key] not in {"0", "1"} for key in CRITERIA):
            raise ValueError(f"{entry['id']}: оценки должны быть 0 или 1.")
        failed = [key for key in CRITERIA if row[key] == "0"]
        failures.update(failed)
        if not failed:
            accepted.append(entry)

    # В знаменатель включены все задания, в том числе не дошедшие до редакторской оценки.
    stats = {
        "total": total,
        "reviewed": len(catalog),
        "accepted": len(accepted),
        "accepted_pct": round(100 * len(accepted) / total, 2),
        "failed_criteria": {key: failures[key] for key in CRITERIA},
    }
    return stats, accepted
