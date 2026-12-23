from pathlib import Path
import re
import tarfile
import time
import hashlib
import subprocess

ROOT = Path.cwd()
TARGET = ROOT / "main.py"
if not TARGET.is_file():
    raise SystemExit("ОШИБКА: main.py не найден. Запустите скрипт из ~/ai_stream.")

branch = subprocess.check_output(["git", "branch", "--show-current"], text=True).strip()
if branch != "upload/scene-assets":
    raise SystemExit(f"ОШИБКА: ожидалась ветка upload/scene-assets, сейчас {branch!r}.")

source = TARGET.read_text(encoding="utf-8")
start = source.find("            parsed = None\n")
end_marker = "            return []"
end = source.find(end_marker, start)
if start < 0 or end < 0:
    raise SystemExit("ОШИБКА: участок разбора GigaChat не совпал с ожидаемой версией. Файл не изменён.")
end += len(end_marker)

new_block = r'''            # GigaChat иногда добавляет Markdown, пояснение или обрывает JSON.
            # Сначала ищем полноценный JSON-объект, затем аккуратно извлекаем поле text.
            parsed = None
            decoder = json.JSONDecoder()
            for pos, char in enumerate(raw):
                if char != "{":
                    continue
                try:
                    candidate, _ = decoder.raw_decode(raw[pos:])
                except json.JSONDecodeError:
                    continue
                if isinstance(candidate, dict) and isinstance(candidate.get("replicas"), list):
                    parsed = candidate
                    break

            if isinstance(parsed, dict) and isinstance(parsed.get("replicas"), list):
                valid_replicas = [
                    rep for rep in parsed["replicas"]
                    if isinstance(rep, dict) and isinstance(rep.get("text"), str) and rep["text"].strip()
                ]
                if valid_replicas:
                    return valid_replicas

            technical_markers = (
                "генеративные языковые модели",
                "во избежание неправильного толкования",
                "ответы на вопросы, связанные с чувствительными темами",
                "временно ограничены",
                "благодарим за понимание",
                "как искусственный интеллект",
                "языковая модель не может",
            )
            raw_lower = raw.lower()
            is_technical_refusal = any(marker in raw_lower for marker in technical_markers)

            if raw and not is_technical_refusal:
                # Восстановление text даже если JSON оборван после начала объекта.
                text_match = re.search(r'"text"\s*:\s*("(?:\\.|[^"\\])*")', raw, re.DOTALL)
                if text_match:
                    try:
                        recovered_text = json.loads(text_match.group(1)).strip()
                    except (json.JSONDecodeError, AttributeError):
                        recovered_text = ""
                    if recovered_text:
                        print("GigaChat: восстановлено поле text из неполного JSON.")
                        return [{"character": "bugor", "emotion": "normal", "action": "none", "text": recovered_text}]

                # Обычный текст и ответ в Markdown-блоке не должны теряться.
                cleaned = re.sub(r"^\s*\x60{3}(?:json)?\s*|\s*\x60{3}\s*$", "", raw, flags=re.IGNORECASE).strip()
                if cleaned and not cleaned.startswith("{"):
                    print("ОТВЕТ БЕЗ JSON: используем обычный текст как реплику Бугра.")
                    return [{"character": "bugor", "emotion": "normal", "action": "none", "text": cleaned}]

            print("ОТВЕТ ПРОПУЩЕН: не удалось разобрать ответ GigaChat.")
            print("ДИАГНОСТИКА GigaChat raw:", repr(raw[:700]))
            return []'''

updated = source[:start] + new_block + source[end:]
if updated == source:
    raise SystemExit("ОШИБКА: изменения не сформированы. Файл не изменён.")

stamp = time.strftime("%Y%m%d_%H%M%S")
backup = Path.home() / f"ai_stream_before_gigachat_json_recovery_{stamp}.tar.gz"
with tarfile.open(backup, "w:gz") as archive:
    archive.add(TARGET, arcname="main.py")

TARGET.write_text(updated, encoding="utf-8")
digest = hashlib.sha256(backup.read_bytes()).hexdigest()
print("ГОТОВО: обработчик GigaChat обновлён.")
print("Теперь он восстанавливает поле text из неполного JSON и выводит фрагмент ответа, если восстановление невозможно.")
print(f"Резервная копия: {backup}")
print(f"Размер: {backup.stat().st_size} байт")
print(f"SHA-256: {digest}")
print(f"Ветка: {branch}")
print(f"HEAD до правки: {subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()}")
