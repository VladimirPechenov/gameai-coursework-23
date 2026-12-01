"""Пересчитать метрики по журналу и выгрузить каталог с редакторским отбором."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib

from gameai.config import BRIEFS_PATH, PROMPT_PATH, ROOT, SCHEMA_PATH
from gameai.metrics import apply_review, merge_repairs, summarize

# График строится в CI на машине без рабочего стола.
matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402


def save_json(path, data):
    """Сохранить JSON в UTF-8. Кириллица остаётся читаемой в GitHub."""
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def plot_quality(path, metrics):
    """Показать обе доли на одной шкале с подписями абсолютных количеств."""
    prompt, schema = metrics["prompt"], metrics["schema"]
    labels = ["Валидно\nТолько промпт", "Валидно\nПромпт + схема API"]
    results = [(prompt["valid_pct"], prompt["valid"]), (schema["valid_pct"], schema["valid"])]
    colors = ["#6b7b90", "#19747b"]
    if "editorial" in metrics:
        editorial = metrics["editorial"]
        labels.append("Принято\nПромпт + схема API")
        results.append((editorial["accepted_pct"], editorial["accepted"]))
        colors.append("#ac6130")

    fig, axis = plt.subplots(figsize=(8, 4.25), layout="constrained")
    bars = axis.bar(labels, [rate for rate, _ in results], color=colors, width=0.56)
    axis.bar_label(bars, [f"{rate:g}%  ({n}/{schema['total']})" for rate, n in results], padding=5, fontsize=11)
    axis.set(ylim=(0, 115), ylabel="Доля от всех заданий, %", yticks=range(0, 101, 20))
    axis.grid(axis="y", alpha=0.23)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    """Выгрузить метрики, каталог и график в новый каталог без запросов к модели."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path, help="Сохранённый журнал модели")
    parser.add_argument("--repair", type=Path, help="Журнал повторных запросов")
    parser.add_argument("--review", type=Path, help="CSV с оценкой карточек")
    parser.add_argument("--out", type=Path, required=True, help="Новый каталог для результатов")
    args = parser.parse_args()
    journal = json.loads(args.journal.read_text(encoding="utf-8"))
    inputs = (BRIEFS_PATH, SCHEMA_PATH, PROMPT_PATH)
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    if hashes != journal["input_sha256"]:
        parser.error("Входные файлы изменены. Для пересчёта требуется версия из прогона.")

    metrics, catalog = summarize(journal["samples"])
    if args.repair:
        repair = json.loads(args.repair.read_text(encoding="utf-8"))
        if repair["source_sha256"] != hashlib.sha256(args.journal.read_bytes()).hexdigest():
            parser.error("Повторы относятся к другому журналу.")
        initial = len(catalog)
        catalog = merge_repairs(journal["samples"], catalog, repair["attempts"])
        metrics["after_repair"] = {
            "attempts": len(repair["attempts"]),
            "recovered": len(catalog) - initial,
            "catalog_size": len(catalog),
        }
    accepted = None
    if args.review:
        with args.review.open(encoding="utf-8-sig", newline="") as stream:
            review = list(csv.DictReader(stream))
        metrics["editorial"], accepted = apply_review(catalog, review, metrics["schema"]["total"])

    args.out.mkdir(parents=True, exist_ok=False)
    save_json(args.out / "metrics.json", metrics)
    save_json(args.out / "catalog.json", catalog)
    if accepted is not None:
        save_json(args.out / "accepted.json", accepted)
    plot_quality(args.out / "quality.png", metrics)
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
