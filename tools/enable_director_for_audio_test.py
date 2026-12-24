from pathlib import Path
from datetime import datetime
import shutil
import sys

target = Path("main.py")
if not target.is_file():
    sys.exit("ОШИБКА: main.py не найден. Запусти команду из ~/ai_stream.")

text = target.read_text(encoding="utf-8")
old_start = '''async def start_worker(app):
    app["youtube_start_event"] = asyncio.Event()
    app["worker_task"] = asyncio.create_task(dialogue_worker())
    app["youtube_chat_task"] = asyncio.create_task(
        youtube_chat_worker(message_queue, app["youtube_start_event"])
    )

async def cleanup_workers(app):
    tasks = [app.get("worker_task"), app.get("youtube_chat_task")]
'''
new_start = '''async def start_worker(app):
    app["youtube_start_event"] = asyncio.Event()
    app["worker_task"] = asyncio.create_task(dialogue_worker())
    app["youtube_chat_task"] = asyncio.create_task(
        youtube_chat_worker(message_queue, app["youtube_start_event"])
    )
    app["director_task"] = asyncio.create_task(director_worker())
    print("Автономные реплики Бугра ВРЕМЕННО ВКЛЮЧЕНЫ для теста.")

async def cleanup_workers(app):
    tasks = [
        app.get("worker_task"),
        app.get("youtube_chat_task"),
        app.get("director_task"),
    ]
'''
if 'app["director_task"]' in text:
    sys.exit("Похоже, director_worker уже подключён. Ничего не менял.")
if old_start not in text:
    sys.exit("Структура start_worker/cleanup_workers отличается от ожидаемой. Ничего не менял; пришли ошибку.")
backup_dir = Path("backups") / ("before-director-test-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
backup_dir.mkdir(parents=True, exist_ok=False)
backup = backup_dir / "main.py"
shutil.copy2(target, backup)
updated = text.replace(old_start, new_start, 1)
if updated == text:
    sys.exit("Замена не выполнена. Исходный файл не изменён.")
target.write_text(updated, encoding="utf-8")
compile(updated, str(target), "exec")
print("Готово: director_worker временно подключён.")
print("Резервная копия:", backup)
print("Синтаксис main.py проверен.")
