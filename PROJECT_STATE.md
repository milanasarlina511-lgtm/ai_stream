# Состояние проекта — Хата на связи

Последняя сверка GitHub: 2026-12-23, после успешного теста синхронизации сцены; branch HEAD `a639cd7d85a0ac1a34f63239a1b934ff824720cb`.

## Репозиторий
- GitHub: milanasarlina511-lgtm/ai_stream
- Рабочая ветка: upload/scene-assets
- Локально: ~/ai_stream
- Сервер: main.py; сцена/редактор: index.html; геометрия: scene_layout.json.
- YouTube-интеграция: youtube_auth.py, youtube_chat.py, youtube_start.py.
- WebSocket endpoint: /ws.

## Назначение
Вертикальное интерактивное шоу со сценой и персонажем Бугор, озвучкой, синхронизацией рта, чатом и YouTube-интеграцией. Долгосрочно: викторины, голосования, подсчёт сообщений, таймеры и результаты.

## КРИТИЧНО: запуск сервера
OBS и браузерная сцена привязаны к порту 8001. Для них использовать только эту команду:
```bash
cd ~/ai_stream && python -c "from main import app; from aiohttp import web; web.run_app(app, host='127.0.0.1', port=8001)"
```
Открывать: http://127.0.0.1:8001

Не использовать `python main.py` для обычного запуска сцены: в самом main.py явно прописано `port=8000`. Поэтому эта команда запускает сервер на 8000, а не 8001.

YouTube worker создаётся внутри основного сервера и ждёт `start_event`. После запуска сервера в другой сессии Termux выполнить:
```bash
cd ~/ai_stream && python youtube_start.py
```
Скрипт только отправляет POST на `http://127.0.0.1:8001/api/youtube/start` и завершается; отдельный listener-процесс запускать не нужно.

## Сцена и редактор
- Формат 9:16. Позиции элементов важны; не сбрасывать и не менять без прямого указания.
- scene_layout.json восстановлен из ~/ai_stream_backup_2026-12-23.tar.gz; пользователь подтвердил результат.
- saved_at внутри JSON: 2026-12-22T23:31:06.165Z. Это не время создания архива.
- В редакторе есть эффекты off, red glow, smooth pulse, light flicker, warm tint; Бугор исключён из эффектов.
- В коммите 65a05013b8ce02dbedfd2c41785cf25d3f01a520 добавлены сворачивание панели, удаление выбранных пользовательских PNG и выбор объекта нажатием на сцене. Браузерная проверка пока не подтверждена.

### Эффекты сцены: сохранение
- Исправлен серверный обработчик `save_scene_layout()` в `main.py`: поле `effects` больше не теряется при записи `scene_layout.json`.
- Сохраняются только `glow`, `pulse`, `flicker`, `warm` для допустимых объектов; `char-bugor` исключён.
- Коммит: 5bbcdbc658eccd11cf097ac9e133904b3d012ad8.
- Требуется pull на Termux, перезапуск сервера 8001 и пользовательская проверка после перезагрузки страницы.

## Вывод сцены в OBS
- В `index.html` добавлен режим `?obs=1` для Browser Source.
- Режим скрывает `#chat-panel`, `#scene-editor` и `#editor-selection`; обычный режим страницы не меняется.
- Сцена занимает доступную область с сохранением пропорции 9:16 и центрируется в окне Browser Source.
- Для вертикального canvas OBS рекомендуется viewport 1080×1920 или точный размер canvas.
- Коммит: a75987f8641e599ac1b50506a6e5e7f3589e8adb.
- Проверка после коммита: содержимое index.html перечитано с GitHub; тест в браузере/OBS ожидает пользователя.

### Синхронизация сцены с GitHub
- В редакторе есть отдельная кнопка «Сохранить + синхронизировать с GitHub»; обычная кнопка сохранения остаётся локальной.
- POST /api/scene-sync формирует SCENE_STATE.md и отправляет в ветку upload/scene-assets только scene_layout.json, SCENE_STATE.md и PNG, указанные в custom_items.
- SCENE_STATE.md содержит ID объектов, имена, файлы, координаты, размеры, поворот, слой и эффект. Точные значения хранятся в scene_layout.json.
- Сервер проверяет ветку и состояние origin; при новых коммитах на GitHub требует `git pull --ff-only`. Уже staged-изменения и конфликты блокируют операцию. Незакоммиченные посторонние файлы остаются нетронутыми: staging выполняется только по точному списку файлов сцены, после чего проверяется allowlist. Сброс и очистка файлов не выполняются.
- Коммиты реализации: main.py 93e992ded840fbd741bbe82e437e0a47929169d4; index.html 068f99bf261fa1626ed12b672947115bcb086e0f (показывает итог синхронизации); regex fix 80e6a1672104caa55efa16fc893a088a251c067f.
- Первый тест на телефоне успешен: пользователь подтвердил «Сохранено на телефоне и синхронизировано с GitHub».
- Проверенный commit: `a639cd7d85a0ac1a34f63239a1b934ff824720cb` (2026-12-23 08:40:23 UTC). В нём изменены только `scene_layout.json`, добавлены `SCENE_STATE.md` и `assets/custom_cd7f34eb-864c-4731-b2f5-852cd3289395.png`.
- Эффект вывески в сохранённом JSON — `pulse` (Плавная пульсация); это зафиксированное состояние, не менять без прямого указания.

## Последние известные коммиты
- `a639cd7d85a0ac1a34f63239a1b934ff824720cb` — первый подтверждённый реальный тест кнопки синхронизации сцены; branch HEAD проверен на GitHub.
- 65a05013b8ce02dbedfd2c41785cf25d3f01a520 — удобство редактора.
- 83183caf7bc246e17f70931659a72d58723d1ee4 — эффекты редактора.
Локальное состояние после дальнейших изменений подтверждать отдельно по фактическому выводу Termux.

## Следующее действие
Уточнить у пользователя, должен ли эффект вывески оставаться `pulse` («Плавная пульсация») или быть `flicker` («Лёгкое мерцание»). До уточнения сцену не менять.


## GigaChat: восстановление ответов из нестандартного формата (2026-12-23)
- Ветка GitHub содержит скрипт `tools/apply_gigachat_json_recovery_fix.py`, commit `e3eff2d5953a406696d306b564dfddc4c879c90f`.
- Пользователь применил скрипт локально к `main.py`; создан backup `~/ai_stream_before_gigachat_json_recovery_20261223_162356.tar.gz` (12585 байт, SHA-256 `3ee2e18c8c0d024522a67fe4875f1a714989f462c515dfa1721323dbab8dff2f`). HEAD до правки: `8d7e8bf077e8d9b39b6e7a62236fafd9e93a19e9`.
- Тест основного сервера на 8001 показал многократные успешные ответы Бугра и озвучку Fish Audio. Лог подтвердил все три пути: корректный JSON, обычный текст/Markdown и восстановление поля `text` из неполного JSON.
- Один ответ GigaChat был штатным отказом по чувствительной теме и был пропущен. Это не ошибка парсера.
- При Ctrl+C aiohttp вывел `GracefulExit`, `CancelledError` и `InvalidStateError` в WebSocket handler. Это отдельная задача graceful shutdown; пока не исправлена и не проверялась отдельно.
- Локальная правка `main.py` ещё не подтверждена как закоммиченная/отправленная в GitHub. Не выполнять pull/reset и не перезаписывать локальный файл.


## Характер Бугра: состояние на 2026-12-23
- В GitHub добавлены bugor_personality.py и tools/apply_bugor_personality.py; пользователь скачал модуль и успешно применил скрипт к локальному main.py.
- dialogue_worker() теперь вызывает assess_viewer() для сообщения зрителя. Состояние зрителей сохраняется в bugor_personality.json отдельно по имени.
- Изолированный тест прошёл: первое оскорбление — колкая реакция; второе — angry; третье — последнее предупреждение; следующее сообщение игнорируется; извинение снимает блокировку.
- Проверка python -m py_compile main.py bugor_personality.py прошла успешно.
- Резерв до работы: ~/ai_stream_before_bugor_personality_20261223_163922.tar.gz, SHA-256 613be25dc4976f1efa35dc5ca06b06b644bffcc1d1d9d8ef1178859185d98cfb; локальная резервная копия, созданная скриптом: main.py.before_bugor_personality_20261223_164030.bak.
- Важно: локальный main.py содержит и прежний JSON recovery, и новое подключение характера. Его не подтверждали как коммит в GitHub. Не делать git pull, reset или перезапись этого файла.
- bugor_personality.json создаётся автоматически после первых сообщений и содержит персональные данные чата; не коммитить и не публиковать.
- Пока подтверждены только синтаксис и изолированная логика. Ответы GigaChat с учётом характера, реальная блокировка в эфире и визуальная тряска ещё не тестировались.


## Android OBS и звук: текущее состояние на 2026-12-24
- OBS установлен на Android-телефон пользователя (сборка скачана с GitHub). Не давать инструкции для desktop OBS/ПК.
- Браузерная сцена воспроизводит голос Бугра чисто. Треск слышен на выходе OBS/в трансляции YouTube; снижение громкости Бугра в OBS не устранило треск.
- В настройках аудио OBS указаны 48 кГц и Stereo. Пока не менять: нет данных, что именно эти параметры вызывают проблему.
- Неизвестно, включены ли два источника, захватывающие один и тот же звук. Следующий шаг: помочь открыть список источников в Android OBS и выяснить, какие источники аудио активны.
- Причина треска не установлена. Дублирование захвата, Android audio capture, микшер/кодирование, нагрузка телефона и клиппинг остаются гипотезами.

## Задержка YouTube: наблюдение пользователя
- После сообщения из второго телефона Бугор появляется локально на экране Android OBS примерно через 5 секунд.
- Зрители YouTube видят ответ с задержкой от ~20 секунд.
- Режим задержки трансляции в YouTube пока неизвестен. Не утверждать, что установлен Ultra-low; проверить его отдельно.

## Перезапуск Termux / YouTube
- Перезапуск Termux завершает основной сервер и сбрасывает in-memory start_event.
- После перезапуска сначала снова поднять сервер на 8001, затем запустить youtube_start.py один раз в другой сессии Termux.
- youtube_chat_worker уже создаётся внутри основного сервера; отдельный listener-процесс не нужен.
- Поиск эфира повторяется раз в 60 секунд; OAuth token кэшируется в token.json и обновляется при необходимости.
- При завершении live chat worker сбрасывает start_event; для следующего эфира требуется повторный запуск youtube_start.py. Автовосстановление после перезапуска не реализовано.
- Файла youtube_chat.log текущая схема не создаёт; смотреть вывод терминала основного сервера.

## Следующий диагностический шаг
Пошагово помочь пользователю открыть в Android OBS список источников и выяснить, какие источники захвата звука включены. Не менять 48 кГц / Stereo до выяснения схемы захвата.


## OBS audio diagnostic update (2026-12-24)
- User clarified that the crackling is heard when listening to the published YouTube livestream playback. This confirms the symptom on the viewer-side YouTube playback, but does not by itself identify whether distortion is introduced in OBS capture/encoding, upload/transport, or YouTube playback.
- Next discriminating test: make a short local recording using the Android OBS app while Bugor speaks, then play that saved recording locally on the phone. If the local recording also crackles, investigate OBS capture/mix/encoding/device load; if it is clean while YouTube playback crackles, investigate livestream output/encoding/network/YouTube path. Do not claim either result before user reports it.
- OBS remains Android-only. Settings observed: 48 kHz, Stereo; one visible source `Android Browser`; mixer shows `Android Browser` active around -24.9 dB. General desktop audio and desktop audio 2 fields appear blank; microphone inputs are disabled. No duplicate source is visible in the screenshots so far, but this does not prove no duplication elsewhere.
- No settings changed and no recording test has been completed yet.


## Голоса Бугра: речь + два певческих тембра (2026-12-24)
- Разговорный Fish Audio ID: `0a690dbeb3984a9f88cd39353880775f`.
- Пение: `b1504c05c4e842d3b38f7bc42fc2e984`, затем `3dfceb838ace41feafbae16259e4dc6b`.
- Подготовлен локальный безопасный патчер `tools/apply_bugor_voice_cycle.py`, commit `5994a0d91a6ff1f9fe8de5132101415d2363fa5f`. Ожидаемая схема: обычная реплика стандартным голосом, затем новый оригинальный двухстрочный куплет GigaChat, исполненный первым и вторым певческими голосами; следующая реплика снова стандартным голосом.
- Резерв перед локальной правкой создаётся самим скриптом в `backups/before-voice-cycle-<timestamp>/main.py`. Скрипт ещё не запускался; runtime-проверки нет.
