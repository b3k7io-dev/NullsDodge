# NullsDodge

Репозиторий с инструментами для статического анализа Android APK (включая игры на движке Supercell Titan).

## Важное предупреждение

Этот репозиторий содержит **только инструменты для анализа** и пайплайн GitHub Actions. Он не содержит APK-файлов, декомпилированного кода или модифицированных бинарников.

Статический анализ `.so` и `smali` **не даёт готовых читов, модов или обходов защиты** для онлайн-игр. Использование модифицированных клиентов в онлайн-играх нарушает условия использования и может привести к бану аккаунта. Инструменты предназначены для образовательных и исследовательских целей.

## Структура

```
NullsDodge/
├── .github/workflows/analyze-brawl-apk.yml   # GitHub Actions пайплайн
├── scripts/
│   ├── inspect_apk.py      # Сводка по APK
│   ├── analyze_so.sh       # Разбор .so библиотек
│   └── search_dump.py      # Поиск по ключевым словам
├── .gitignore
└── README.md
```

## Пайплайн (GitHub Actions)

### Как запустить

1. Откройте репозиторий на GitHub → вкладка **Actions**.
2. Выберите workflow **Analyze Brawl APK (Static Analysis)**.
3. Нажмите **Run workflow** и заполните параметры:
   - `apk_url` — прямая ссылка на APK (скачивается на раннере, не коммитится в git).
   - `apk_path` — путь к APK в репо/релизе (если уже загружен).
   - `abi` — архитектура (`arm64-v8a`, `armeabi-v7a`, `all`).
   - `run_jadx` — декомпиляция `classes*.dex` в Java.
   - `run_apktool` — распаковка манифеста, ресурсов и smali.
   - `analyze_so` — разбор нативных `.so` (включая `libg.so`).
   - `jadx_xmx` — размер heap для JADX (по умолчанию `4g`).

### Скачивание артефактов с телефона

1. После завершения workflow откройте вкладку **Actions** → выберите запуск.
2. В разделе **Artifacts** скачайте `brawl-apk-analysis` (ZIP-архив).
3. Распакуйте на телефоне: внутри будут `inspect_report.json`, `search_report.json`, папки `apktool/`, `jadx/`, `so_analysis/`.

### Лимиты

- GitHub Actions: 2 GB на один артефакт, 10 GB суммарно, 6 часов на job.
- Архив автоматически разбивается на части при превышении 1.9 GB.
- Временные файлы удаляются перед загрузкой артефактов.

## Локальный запуск скриптов

```bash
# Инспекция APK
python3 scripts/inspect_apk.py game.apk --out out/inspect.json

# Разбор .so
bash scripts/analyze_so.sh game.apk out/so_analysis arm64-v8a

# Поиск по ключевым словам
python3 scripts/search_dump.py --root out/ --keywords "supercell,brawl,libg,cheat" --out out/search.json
```

## Требования

- Python 3.8+
- bash, unzip, readelf, strings, (опционально) llvm-objdump / objdump
- Для пайплайна: GitHub Actions runner (ubuntu-latest)

## Конфиденциальность и авторские права

- Не коммитьте APK, ZIP или дампы в git (см. `.gitignore`).
- Все права на оригинальные игры принадлежат их правообладателям (Supercell и др.).
- Инструменты предназначены для статического анализа и обучения.
