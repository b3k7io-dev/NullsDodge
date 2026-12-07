# Декомпиляция APK и .so через GitHub Actions

Workflow: `.github/workflows/decompile-apk.yml` → **Decompile APK (Java + smali + native .so)**

## Что получится на выходе

| Артефакт | Содержимое | Инструмент |
|---|---|---|
| `jadx-java-sources` | Java-код из `classes*.dex` | JADX |
| `apktool-smali-resources` | `AndroidManifest.xml`, ресурсы, smali | apktool |
| `native-<abi>__<lib>.so` (по одному на библиотеку) | `<lib>.c` (псевдо-C всех функций), `.functions.tsv`, `.strings.txt`, `readelf.txt`, `dynsyms.txt`, `ghidra.log`, `.summary.txt` | Ghidra headless |
| `info` | SHA-256 APK, список найденных .so | — |

> **Важно:** из `.so` нельзя получить исходники. Ghidra выдаёт *псевдо-C*: имена функций будут `FUN_00123456`, локальные переменные `local_18`, `param_1` и т.д. У стрипнутых и обфусцированных библиотек (например, `libg.so` у игр Supercell) читаемость ограничена. Java из JADX тоже не 1:1 с оригиналом, особенно при обфускации.

## Установка

1. Скопируйте файл в репозиторий с сохранением пути `.github/workflows/decompile-apk.yml`.
2. Закоммитьте в `main`.
3. Откройте **Actions** → **Decompile APK…** → **Run workflow**.

Скрипты из `scripts/` для этого workflow не нужны: всё встроено.

## Запуск

Параметры формы:

| Параметр | Что вводить |
|---|---|
| `apk_url` | Прямая ссылка на `.apk` / `.xapk` / `.apks` |
| `apk_path` | Либо путь к файлу в репозитории (если `apk_url` пуст) |
| `abi` | `arm64-v8a` (по умолчанию), `armeabi-v7a`, `x86_64`, `x86`, `all` |
| `so_filter` | Regex по имени библиотеки, например `^libg\.so$`. Пусто = все |
| `run_apktool`, `run_jadx`, `run_ghidra` | Включить/выключить этапы |
| `jadx_xmx` | Heap JADX, по умолчанию `6g` |
| `ghidra_budget_min` | Лимит минут на одну .so, по умолчанию 300 |

Из консоли (GitHub CLI):

```bash
gh workflow run decompile-apk.yml \
  -f apk_url="https://example.com/app.apk" \
  -f abi=arm64-v8a \
  -f so_filter='^libg\.so$'
gh run watch
gh run download --dir result      # скачать все артефакты
```

### Если APK большой или у вас нет прямой ссылки

В git файлы больше 100 МБ не лягут. Варианты: загрузить APK как asset в **Releases** (и взять ссылку на asset) или положить на любое файловое хранилище с прямой ссылкой. Если репозиторий публичный, релиз увидят все, поэтому для чужих APK лучше использовать приватный репозиторий.

## Как работает

1. **prepare**: скачивает APK, распаковывает XAPK/APKS, достаёт `lib/**/*.so`, фильтрует по `abi`/`so_filter` и строит матрицу.
2. **java** (параллельно): apktool и JADX по каждому `.apk` (base и сплиты).
3. **native** (параллельно, до 4 библиотек сразу): readelf/strings и Ghidra headless; каждая .so в отдельном job со своим лимитом 6 ч.

## Как читать результат

```bash
# Java: поиск по строкам и классам
grep -rn "keyword" jadx/base/sources | head

# smali и манифест
less apktool/base/AndroidManifest.xml

# Нативный код
less native/libg.so.c
grep -n "keyword" native/libg.so.strings.txt         # найти адрес строки
grep -n "FUN_" native/libg.so.functions.tsv | head   # список функций
cat native/libg.so.summary.txt                       # сколько функций удалось декомпилировать
```

Для навигации по крупному `.c` удобнее открыть оригинальную `.so` в Ghidra локально, чтобы видеть перекрёстные ссылки и переименовывать функции. Экспорт из workflow хорошо подходит для grep и быстрого обзора.

## Время и лимиты

- Небольшая .so (до ~5 МБ): минуты.
- Большая стрипнутая (20–50+ МБ, как `libg.so`): от 1 до 5+ часов. Если лимит `ghidra_budget_min` исчерпан, в `.summary.txt` будет `time_budget_exceeded=True`, а в `.c` попадёт то, что успело декомпилироваться. Для максимума ставьте `ghidra_budget_min=330` и запускайте только одну библиотеку через `so_filter`.
- Артефакты хранятся 14 дней; на один артефакт действуют лимиты GitHub. Для приватных репозиториев учитывайте минуты Actions.
- Версии инструментов закреплены в блоке `env:` вверху workflow (`JADX_VERSION`, `APKTOOL_VERSION`, `GHIDRA_VERSION`/`GHIDRA_DATE`). Если ссылка на релиз изменилась, обновите их. Ghidra 11.x требует JDK 21.

## Частые проблемы

| Симптом | Причина / решение |
|---|---|
| `has_libs=false`, native пропущен | В APK нет нужной ABI (в XAPK .so часто в `config.arm64_v8a.apk`) или фильтр слишком строгий. Попробуйте `abi=all` |
| JADX пишет errors / `Code restructure failed` | Нормально для обфусцированного кода; такие методы JADX оставляет как есть в закомментированном виде |
| OOM в JADX | Увеличьте `jadx_xmx` до `8g` (на раннере 16 ГБ RAM) |
| Ghidra упал по таймауту | Смотрите `ghidra.log` и `summary.txt`, увеличьте `ghidra_budget_min` |

## Юридическое замечание

Используйте только для APK, которые вы вправе анализировать (ваши приложения, исследования безопасности, интероперабельность, образовательные цели). Условия использования и авторское право зависят от приложения и юрисдикции. Результаты не публикуйте в открытом виде.
