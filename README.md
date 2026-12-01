# Генератор предметов «Дозор Соляной гавани»

Курсовая работа по дисциплине «Игровой искусственный интеллект», ВолгГТУ.

Вариант №23. Печенов В. В., ИВТ-465.

[Протокол выполнения](docs/protocol/README.md) ·
[Пояснительная записка, PDF](docs/report/coursework-23-pechenov.pdf) ·
[Презентация, PPTX](docs/defense/coursework-23-defense.pptx) ·
[Демо, MP4](https://github.com/VladimirPechenov/gameai-coursework-23/releases/download/v1.0/demo.mp4)

## Задача и результат

Для вымышленного мира приморского фэнтези модель Qwen2.5 7B
сгенерировала названия, описания и эффекты по 50 брифам. Программа обращается
к локальному API Ollama, проверяет каждый ответ по JSON-схеме и сохраняет
исходный текст. После одного повторного запроса каталог содержит 50 валидных
карточек с уникальными названиями. Редакторскую рубрику прошли 29 из 50.

| Показатель | Результат |
| --- | ---: |
| Валидные первые ответы, схема в тексте промпта | 50/50 (100%) |
| Валидные первые ответы, схема также в API | 49/50 (98%) |
| Карточки после повторного запроса | 50/50 (100%) |
| Описания, принятые по редакторской рубрике | 29/50 (58%) |

[Каталог](results/verified/catalog.json) · [Принятые карточки](results/verified/accepted.json) ·
[Метрики](results/verified/metrics.json) · [Оценка по каждой карточке](results/review.csv)

## Быстрый старт

Python 3.10+ и терминал в корне репозитория.

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux / macOS
# source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest
```

Пересчёт опубликованного эксперимента выполняется без Ollama.

```bash
python experiments/evaluate.py results/runs/20261201T113938Z.json --repair results/repair.json --review results/review.csv --out runs/reproduced
```

Для новой генерации требуется локально запущенная Ollama с моделью `qwen2.5:7b`.

```bash
ollama pull qwen2.5:7b
python experiments/run_baseline.py --limit 3 --output runs/quick.json
```

[Полный запуск и повтор для отклонённых карточек](docs/protocol/README.md#воспроизведение)

## Структура репозитория

| Путь | Назначение |
| --- | --- |
| [data](data/README.md) и [prompts](prompts/item.txt) | Брифы, контракт карточки и инструкция модели |
| [src/gameai](src/gameai) | Клиент API, валидация и метрики |
| [experiments](experiments) | Парный запуск, адресный повтор и пересчёт |
| [results](results) | Журналы, редакторская оценка, выгрузки и график |
| [tests](tests) | Модульные проверки без загрузки модели |
| [docs/report](docs/report/README.md) и [docs/adr](docs/adr/0001-structured-generation.md) | Пояснительная записка и обоснование архитектурного решения |

Этапы работы зафиксированы в [Issues](https://github.com/VladimirPechenov/gameai-coursework-23/issues)
и [Milestones](https://github.com/VladimirPechenov/gameai-coursework-23/milestones?state=all).
Основа репозитория — [Python-шаблон преподавателя](https://github.com/kolesnikov-vstu-gameai/gameai-template-python).
