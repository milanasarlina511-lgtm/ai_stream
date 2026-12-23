#!/usr/bin/env python
"""Apply the mobile chat input layout fix without overwriting local scene work."""
from pathlib import Path
from datetime import datetime
import hashlib, os, subprocess, tarfile

root = Path.cwd()
target = root / "index.html"
if not target.is_file() or not (root / "main.py").is_file():
    raise SystemExit("Открой Termux в папке ~/ai_stream. Файлы проекта не найдены.")

source = target.read_text(encoding="utf-8")
if "#chat-form" not in source or "#viewer-name" not in source or "#msgInput" not in source:
    raise SystemExit("Не найдены ожидаемые элементы чата. Файл не изменён.")
marker = "/* MOBILE CHAT INPUT FIX */"
if marker in source:
    print("Правка поля чата уже установлена. Повторно ничего не меняю.")
    raise SystemExit(0)

stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
home = Path.home()
backup = home / f"ai_stream_before_chat_input_fix_{stamp}.tar.gz"
with tarfile.open(backup, "x:gz") as archive:
    archive.add(target, arcname="index.html")
digest = hashlib.sha256(backup.read_bytes()).hexdigest()
branch = subprocess.run(["git", "branch", "--show-current"], cwd=root, text=True, capture_output=True).stdout.strip() or "не определена"
head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, text=True, capture_output=True).stdout.strip() or "не определён"

css = """
/* MOBILE CHAT INPUT FIX */
#chat-form {
    display:flex;
    flex-wrap:wrap;
    gap:8px;
    width:100%;
    align-items:center;
}
#viewer-name {
    flex:0 1 32%;
    width:32%;
    min-width:90px;
    max-width:none;
}
#msgInput {
    flex:1 1 100%;
    width:100%;
    min-width:0;
    min-height:54px;
    box-sizing:border-box;
    padding:15px 16px;
    border:1px solid rgba(255,255,255,.28);
    border-radius:16px;
    background:#20232b;
    color:#fff;
    font-size:18px;
    line-height:1.35;
}
#msgInput::placeholder {
    color:#c6cad4;
    opacity:1;
}
"""
pos = source.lower().rfind("</style>")
if pos < 0:
    raise SystemExit("Не найден закрывающий тег style. Резервная копия создана, файл не изменён.")
updated = source[:pos] + css + "\n" + source[pos:]
target.write_text(updated, encoding="utf-8")
print("ГОТОВО: поле сообщения теперь занимает отдельную широкую строку.")
print(f"Резервная копия: {backup}")
print(f"Размер: {backup.stat().st_size} байт")
print(f"SHA-256: {digest}")
print(f"Ветка: {branch}")
print(f"HEAD до правки: {head}")
