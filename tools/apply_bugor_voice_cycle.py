#!/usr/bin/env python
from pathlib import Path
from datetime import datetime
import shutil
import py_compile

path = Path("main.py")
if not path.is_file():
    raise SystemExit("ОШИБКА: main.py не найден. Запусти команду из ~/ai_stream.")

source = path.read_text(encoding="utf-8")

old_tts = '''async def fish_tts(text):
    url = "https://api.fish.audio/v1/tts"
    headers = {
        "Authorization": f"Bearer {FISH_KEY}",
        "Content-Type": "application/json",
        "model": "s3-pro-free"
    }
    data = {
        "text": text,
        "reference_id": "4697d1cd8d97445fa99b96a66ee91963",
        "format": "mp3"
    }
'''
new_tts = '''SPEAKING_VOICE_ID = "0a690dbeb3984a9f88cd39353880775f"
SINGING_VOICE_IDS = (
    "b1504c05c4e842d3b38f7bc42fc2e984",
    "3dfceb838ace41feafbae16259e4dc6b",
)

async def generate_song_excerpt():
    """Generate a short, original Bugor song couplet; never quote existing songs."""
    async with aiohttp.ClientSession() as session:
        token = await get_token(session)
        url = "https://api.giga.chat/v1/chat/completions"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token}"}
        payload = {
            "model": "GigaChat-2-Max",
            "profanity_check": False,
            "messages": [
                {"role": "system", "content": "Ты сочиняешь только оригинальные короткие песенные отрывки на русском языке. Не цитируй и не переделывай существующие песни, не копируй стиль конкретных исполнителей. Напиши новый смешной куплет для персонажа Бугор."},
                {"role": "user", "content": "Придумай один короткий песенный отрывок из двух рифмованных строк, максимум 18 слов. Тема: весёлый эфир «Хата на связи». Верни только текст куплета, без кавычек и пояснений."}
            ],
            "temperature": 1.0,
            "max_tokens": 90
        }
        async with session.post(url, headers=headers, json=payload, ssl=ssl_ctx) as r:
            body = await r.text()
            if r.status != 200:
                raise RuntimeError(f"GigaChat song HTTP {r.status}: {body[:300]}")
            result = json.loads(body)
            song = result["choices"][0]["message"]["content"].strip().strip('"«»')
            if not song:
                raise RuntimeError("GigaChat вернул пустой песенный отрывок.")
            return song[:400]

async def fish_tts(text, voice_id=SPEAKING_VOICE_ID):
    url = "https://api.fish.audio/v1/tts"
    headers = {
        "Authorization": f"Bearer {FISH_KEY}",
        "Content-Type": "application/json",
        "model": "s3-pro-free"
    }
    data = {
        "text": text,
        "reference_id": voice_id,
        "format": "mp3"
    }
'''
if source.count(old_tts) != 1:
    raise SystemExit("ОШИБКА: блок fish_tts не совпал с ожидаемым. Файл не изменён.")
source = source.replace(old_tts, new_tts, 1)

marker = "                await asyncio.sleep(0.1)\n"
singing = '''                await asyncio.sleep(0.1)

                # После обычной реплики Бугор исполняет новый куплет двумя отдельными певческими голосами.
                try:
                    song_text = await generate_song_excerpt()
                    print("ПЕСЕННЫЙ ОТРЫВОК:", song_text)
                    for singing_voice_id in SINGING_VOICE_IDS:
                        singing_message = {
                            "character": "bugor",
                            "emotion": "normal",
                            "action": "none",
                            "text": song_text,
                            "audio": await fish_tts(song_text, voice_id=singing_voice_id)
                        }
                        singing_payload = json.dumps(singing_message, ensure_ascii=False)
                        for ws in list(connected_clients):
                            try:
                                await ws.send_str(singing_payload)
                            except Exception:
                                connected_clients.discard(ws)
                        await asyncio.sleep(0.1)
                except Exception as song_error:
                    print(f"Ошибка песенного блока: {song_error}")
'''
if source.count(marker) != 1:
    raise SystemExit("ОШИБКА: точка вставки песенного блока найдена не один раз. Файл не изменён.")
source = source.replace(marker, singing, 1)

backup_dir = Path("backups") / ("before-voice-cycle-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
backup_dir.mkdir(parents=True, exist_ok=False)
shutil.copy2(path, backup_dir / "main.py")
path.write_text(source, encoding="utf-8")
try:
    py_compile.compile(str(path), doraise=True)
except Exception:
    shutil.copy2(backup_dir / "main.py", path)
    raise

print("Готово: основной и два певческих голоса подключены.")
print("Резервная копия:", backup_dir / "main.py")
print("Синтаксис main.py проверен.")
