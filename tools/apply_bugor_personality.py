#!/usr/bin/env python3
"""Apply Bugor's persistent viewer-personality integration without replacing main.py."""
from pathlib import Path
import shutil
import time

root = Path.home() / "ai_stream"
main_path = root / "main.py"
if Path.cwd().resolve() != root.resolve():
    raise SystemExit("ОШИБКА: запусти скрипт из ~/ai_stream.")
if not main_path.exists():
    raise SystemExit("ОШИБКА: main.py не найден.")

source = main_path.read_text(encoding="utf-8")
if "from bugor_personality import assess_viewer" in source:
    raise SystemExit("ОСТАНОВКА: интеграция характера уже присутствует. Ничего не менял.")

import_anchor = "from youtube_chat import youtube_chat_worker"
if import_anchor not in source:
    raise SystemExit("ОШИБКА: не найден ожидаемый импорт youtube_chat_worker. Файл не изменён.")

worker_anchor = """        print("ИСТОЧНИК:", "АВТОДИРЕКТОР" if is_director else f"ЧАТ ({viewer_name})", "| в буфере:", message_queue.qsize())

        try:"""
worker_replacement = """        personality = {"blocked": False, "emotion": "normal", "action": "none", "prompt": ""}
        if not is_director:
            personality = assess_viewer(viewer_name, user_msg)
            if personality.get("blocked"):
                print(f"БУГОР: {viewer_name} временно игнорируется до извинения.")
                log_dialogue(f"ЧАТ: {viewer_name}", user_msg, "[Бугор не ответил: зритель в игноре до извинения]")
                message_queue.task_done()
                await asyncio.sleep(0.2)
                continue

        print("ИСТОЧНИК:", "АВТОДИРЕКТОР" if is_director else f"ЧАТ ({viewer_name})", "| в буфере:", message_queue.qsize())

        try:"""
if worker_anchor not in source:
    raise SystemExit("ОШИБКА: не найден блок dialogue_worker. Файл не изменён.")

history_anchor = '                    "content": f"Зритель {viewer_name} написал: {user_msg}"'
history_replacement = '                    "content": f"Зритель {viewer_name} написал: {user_msg}\\n\\nИНСТРУКЦИЯ ПО ХАРАКТЕРУ БУГОРА: {personality.get(\'prompt\', \'\')}"'
if history_anchor not in source:
    raise SystemExit("ОШИБКА: не найдено место добавления сообщения в chat_history. Файл не изменён.")

source = source.replace(import_anchor, import_anchor + "\nfrom bugor_personality import assess_viewer", 1)
source = source.replace(worker_anchor, worker_replacement, 1)
source = source.replace(history_anchor, history_replacement, 1)

backup = root / f"main.py.before_bugor_personality_{time.strftime('%Y%m%d_%H%M%S')}.bak"
shutil.copy2(main_path, backup)
main_path.write_text(source, encoding="utf-8")

compile(source, str(main_path), "exec")
print("ГОТОВО: подключена система характера Бугра.")
print(f"Резерв main.py: {backup}")
print("Создаётся bugor_personality.json автоматически после первых сообщений.")
print("Проверка синтаксиса main.py: успешно.")
