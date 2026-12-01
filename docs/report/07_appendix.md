# Приложение А. Воспроизведение

В рабочем каталоге репозитория создаётся виртуальная среда Python, затем устанавливаются зависимости. Модульные тесты выполняются без модели.

```text
python -m venv .venv
python -m pip install -r requirements.txt
python -m pytest
```

После создания среды используется её интерпретатор. В Linux или macOS среда активируется через `source .venv/bin/activate`, в Windows PowerShell — посредством `.venv\Scripts\Activate.ps1`.

Для короткой демонстрации нужно запустить Ollama и выполнить две команды.

```text
ollama pull qwen2.5:7b
python experiments/run_baseline.py --limit 3 --output runs/quick.json
```

Полный опыт выполняется командой `python experiments/run_baseline.py`. Путь к журналу выводится после прогона. Повтор использует журнал этого запуска и создаёт отдельный файл командой `python experiments/repair_items.py JOURNAL --output runs/repair.json`. Здесь JOURNAL — путь к созданному журналу.

Пересчёт опубликованных результатов запускается по существующему журналу, журналу повтора и редакторскому CSV. Полная команда приведена в [README](../../README.md). На выходе сохраняются метрики, каталог, набор принятых карточек и график. Выходной каталог должен быть новым.

| Материал | Путь |
| --- | --- |
| Первичные ответы | `results/runs/20261201T113938Z.json` |
| Повтор запроса | `results/repair.json` |
| Редакторские решения | `results/review.csv` |
| Готовые выгрузки | `results/verified/` |
