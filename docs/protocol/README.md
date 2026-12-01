# Протокол выполнения курсовой работы

**Печенов В. В., ИВТ-465. Вариант №23.** Разработка системы игрового искусственного интеллекта для генерации названий и описаний предметов в структурированном формате. Получен каталог из 50 валидных карточек с уникальными названиями. По редакторской рубрике принято 29 карточек. [Строка задания](https://docs.google.com/spreadsheets/d/1liE9ELAAjFqHGY2OmzhllE37fJQwVfpTc6HcX748Ea0/edit?gid=638671455#gid=638671455&range=A25:J25)

## 1. Бриф, стиль и контракт карточки

Дизайнеру нужен первый набор карточек для игры «Дозор Соляной гавани». Бриф — краткое задание с категорией и назначением предмета. В таблице по десять брифов на каждую из пяти категорий. Например, бриф №01 задаёт инструмент для разметки безопасной тропы в тумане. Промпт, или текст инструкции модели, описывает приморский мир, задаёт русский язык и просит формулировать эффект по назначению из брифа. [Входная строка №01](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/data/briefs.csv#L1-L5) · [Промпт](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/prompts/item.txt#L1-L22)

JSON — текстовый формат для передачи данных, а JSON Schema — формальное описание допустимых полей и значений. Модель выдаёт `name` (название, 3–48 символов), `category` (категория из справочника), `description` (внешний вид или происхождение, 45–240 символов) и `effect` (игровое действие, 15–140 символов). Пустые по смыслу пробельные строки и дополнительные поля отклоняются. [Схема карточки](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/data/item.schema.json#L4-L14)

## 2. Два запроса к модели на один бриф

В обоих режимах локальная Qwen2.5 7B в Ollama получает одинаковый текст и одинаковые параметры. В режиме `prompt` схема присутствует в инструкции. В режиме `schema` она дополнительно передаётся в параметре API `format`, чтобы движок ограничивал выдачу токенов. Токен — единица текста, которую обрабатывает модель. Режимы получают одинаковый `seed`, число для инициализации генератора случайности. Для позиции №01 использован seed 23, для №31 — 53. Температура 0,6 задаёт степень случайности. Сценарий сохраняет сырой текст и причину завершения запроса. [Параметры](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/src/gameai/config.py#L5-L14) · [Общий запрос и поле format](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/src/gameai/generator.py#L24-L39) · [Парный цикл](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/experiments/run_baseline.py#L39-L56)

После пилотного запуска промпт уточнён. В него внесены целевые длины, ограничения на вымышленные слова и просьба сохранить предмет и действие из брифа. Пилот дал 46/50 валидных ответов в режиме `prompt` и 49/50 в `schema`. Основной опыт проведён с обновлённым промптом. [Сохранённый пилот](../../results/pilot/README.md)

## 3. Проверка структуры и повтор

Исходный ответ обрабатывается без очистки. `json.loads` разбирает текст, а `jsonschema.Draft202012Validator` прикладывает схему Draft 2020-12 к полученному объекту. Собственный код дополнительно отклоняет повторяющиеся ключи, специальные числовые значения, отсутствующие в JSON, и несовпадение категории с брифом. Например, `relic` — допустимая категория, но она не пройдёт проверку на бриф с `tool`. [Разбор и валидация](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/src/gameai/generator.py#L42-L70)

Бриф №31 требует волокно для изготовления прочной бечевы. Первый ответ режима `schema` разобрался как JSON, но его поле `effect` содержало 491 символ при максимуме 140. Повтор с seed 103 передал модели замечание валидатора. Новый эффект «Используется для изготовления прочной бечевы для ремонта мачт.» прошёл проверку. Порядок восстановления не меняет статистику первых ответов. [Исходный ответ №31](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/results/runs/20261201T113938Z.json#L680-L698) · [Повтор](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/results/repair.json#L1-L13) · [Включение в каталог](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/src/gameai/metrics.py#L56-L76)

Итоговый каталог хранит запись на бриф с полями `id` и `item`. При подсчёте уникальности имена приводятся к единой записи Unicode, регистру и пробелам, а «ё» заменяется на «е». Например, «Камышовый маячок» и «КАМЫШОВЫЙ   МАЯЧОК» дают один ключ. Это проверено модульным тестом. [Нормализация и каталог](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/src/gameai/metrics.py#L12-L38) · [Проверка дубля](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/tests/test_smoke.py#L57-L82)

## 4. Пример и редакторская оценка

На входе для позиции №01 указан фонарь для разметки безопасной тропы. Модель вернула объект:

```json
{
  "name": "Туманный указатель",
  "category": "tool",
  "description": "Маленький фонарь с тонкой ручкой и узорчатым боком. Внутри зажжена свеча, освещающая туман.",
  "effect": "Светит ярким светом, позволяя размечать безопасную тропу в плотном тумане."
}
```

Объект прошёл парсер, схему и сверку категории. ИИ-ассистент оценил его по трём критериям. `style` проверяет уместность в приморском фэнтези, `fit` — сохранение предмета и действия брифа, `language` — читаемость по-русски без существенной правки. Свеча в фонаре и разметка тропы дали 1 по каждому критерию, и карточка вошла в принятую выборку. [Запись каталога №01](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/results/verified/catalog.json#L1-L11) · [Решение по №01](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/results/review.csv#L1-L3)

Для позиции №50 JSON прошёл техническую проверку. Редакторская оценка за соответствие брифу равна 0. Брошь открывает закрытый сектор маяка, хотя задание требует памятную запись о помощи смотрителю. Код сохраняет исходную карточку и помещает в `accepted.json` только записи с тремя единицами. Принятые и отклонённые тексты зафиксированы без переписывания. [Запись каталога №50](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/results/verified/catalog.json#L443-L452) · [Решение по №50](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/results/review.csv#L49-L51) · [Применение рубрики](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/src/gameai/metrics.py#L79-L106)

## 5. Результаты эксперимента

Для каждого режима доля валидных первых ответов равна `100 × V / N`, где `V` — число исходных ответов, прошедших разбор, схему и сверку категории, а `N` — число брифов. Доля принятых описаний равна `100 × K / N`, где `K` — число карточек с тремя единицами. Обе доли измерены в процентах при `N = 50`. [Расчёт валидности](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/src/gameai/metrics.py#L39-L53) · [Расчёт принятия](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/src/gameai/metrics.py#L98-L106)

| Измерение | Число | Доля |
| --- | ---: | ---: |
| Валидные первые ответы режима `prompt` | 50/50 | 100% |
| Валидные первые ответы режима `schema` | 49/50 | 98% |
| Валидные уникальные карточки после одного повтора | 50/50 | 100% |
| Принятые карточки итогового каталога | 29/50 | 58% |

![Доли валидных и принятых карточек](../../results/verified/quality.png)

Горизонтальная ось показывает два режима проверки первых ответов и итоговый отбор, вертикальная — процент от 50 заданий. Базовый режим в этом прогоне опередил режим со схемой на 2 процентных пункта. В пилоте направление разницы было обратным. Результат ограничен одной моделью, двумя зафиксированными прогонами с разными промптами и конкретной редакторской рубрикой. Редакторская оценка выполнена ИИ-ассистентом и относится к основному каталогу. [Метрики](../../results/verified/metrics.json) · [Журнал основного прогона](../../results/runs/20261201T113938Z.json) · [Таблица оценок](../../results/review.csv)

## Структура реализации

| Файл | Назначение |
| --- | --- |
| [config.py](../../src/gameai/config.py) · [briefs.csv](../../data/briefs.csv) · [item.schema.json](../../data/item.schema.json) · [item.txt](../../prompts/item.txt) | Параметры вызова и входные материалы |
| [generator.py](../../src/gameai/generator.py) | HTTP-клиент Ollama, составление запроса и строгая проверка ответа |
| [run_baseline.py](../../experiments/run_baseline.py) | Парное сравнение и журнал первичных ответов |
| [repair_items.py](../../experiments/repair_items.py) | Один запрос на каждый отсутствующий элемент каталога |
| [metrics.py](../../src/gameai/metrics.py) | Пересчёт статусов, уникальность и редакторский отбор |
| [evaluate.py](../../experiments/evaluate.py) | Сверка SHA-256, экспорт JSON и построение диаграммы |
| [test_smoke.py](../../tests/test_smoke.py) · [CI](../../.github/workflows/ci.yml) | 13 модульных тестов и пересчёт сохранённого эксперимента в GitHub Actions |
| [ADR-0001](../adr/0001-structured-generation.md) · [пояснительная записка](../report/README.md) | Выбор схемы и описание проекта |

## Воспроизведение

Python 3.10+ и окружение с зависимостями из [requirements.txt](../../requirements.txt).
Сохранённые данные пересчитываются без запуска модели. Выход указывается в новом каталоге.

```bash
python -m pip install -r requirements.txt
python -m ruff check .
python -m pytest
python experiments/evaluate.py results/runs/20261201T113938Z.json --repair results/repair.json --review results/review.csv --out runs/reproduced
```

Для новой генерации требуется Ollama по адресу `http://127.0.0.1:11434`.
При необходимости адрес меняется через `--url`. Запуск с `--limit 3`
выполняет шесть обращений к модели, а полный — сто.

```bash
ollama pull qwen2.5:7b
python experiments/run_baseline.py --limit 3 --output runs/quick.json
python experiments/run_baseline.py --output runs/full.json
python experiments/repair_items.py runs/full.json --output runs/full-repair.json
python experiments/evaluate.py runs/full.json --repair runs/full-repair.json --out runs/new-catalog
```

Для нового каталога текстовые оценки заполняются заново в CSV по рубрике.
Исходные цифры получены при реальном вызове модели. Офлайн-команда повторно
разбирает журнал и сверяет результаты. Битовая идентичность новой генерации
на другой версии движка или оборудовании не предполагается. [Сверка входов и экспорт](https://github.com/VladimirPechenov/gameai-coursework-23/blob/c8a64905fc862e0e3f1454c25197ccecd657bab5/experiments/evaluate.py#L47-L85)
