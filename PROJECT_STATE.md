# Состояние проекта — Хата на связи

Последняя сверка: 2026-12-23.

## Репозиторий
- GitHub: milanasarlina511-lgtm/ai_stream
- Рабочая ветка: upload/scene-assets
- Локально: ~/ai_stream
- Сервер: main.py; сцена/редактор: index.html; геометрия: scene_layout.json.
- YouTube-интеграция: youtube_auth.py, youtube_chat.py, youtube_start.py.
- WebSocket endpoint: /ws.

## Назначение
Вертикальное интерактивное шоу со сценой и персонажем Бугор, озвучкой, синхронизацией рта, чатом и YouTube-интеграцией. Долгосрочно: викторины, голосования, подсчёт сообщений, таймеры и результаты.

## OBS и запуск
OBS привязан к 8001. Не менять порт на 8000.
Команда: cd ~/ai_stream && python -c "from main import app; from aiohttp import web; web.run_app(app, host='127.0.0.1', port=8001)"
URL: http://127.0.0.1:8001
Прямой python main.py ранее запускал порт 8000. Для OBS нужен явный запуск на 8001.

## Сцена
- Формат 9:16. Позиции элементов важны; не сбрасывать и не менять без прямого указания.
- scene_layout.json восстановлен из ~/ai_stream_backup_2026-12-23.tar.gz.
- Восстановление подтвердил пользователь словами «Да все то».
- saved_at внутри JSON: 2026-12-22T23:31:06.165Z. Это не время создания архива.

## Эффекты
Последний известный коммит добавил CSS-эффекты off, red glow, smooth pulse, light flicker, warm tint. Изменён index.html; Бугор исключён из эффектов.

## Известная HEAD GitHub
83183caf7bc246e17f70931659a72d58723d1ee4 — Add lightweight effects controls to scene editor.
Локальную синхронизацию не считать подтверждённой, пока не проверены git rev-parse HEAD и git status.

## Следующее
Поддерживать AI_HANDOFF.md, CHANGELOG_WORK.md и BACKUPS.md. Не менять саму сцену ради документации.