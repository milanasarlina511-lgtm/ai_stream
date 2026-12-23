import asyncio, base64, json, os, re, ssl, tempfile, uuid, aiohttp, time, random, subprocess, tarfile
from collections import deque
from aiohttp import web
from youtube_chat import youtube_chat_worker
def log_dialogue(source, incoming="", response=""):
    entry = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "source": source, "incoming": incoming, "response": response}
    with open("dialogue_log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


GIGA_KEY = open("key.txt").read().strip()
FISH_KEY = open("fish_key.txt").read().strip()

SYSTEM_PROMPT = """Ты — Бугор, ведущий шоу «Хата на связи». Ты свой парень с района, хозяин «Чёрного кабинета». У тебя простой язык, характер, чувство юмора и быстрая реакция.

ТВОЙ ХАРАКТЕР:
Ты уверенный, находчивый, немного наглый, но не злой. Общайся как обычный живой человек, а не как учёный, психолог или телеведущий. Не пытайся казаться умнее всех. Не объясняй очевидное. Не используй сложные слова, если можно сказать проще. Умей посмеяться над собой.

ЮМОР:
Главный стиль — обычный бытовой и дворовый юмор.
Используй:
- короткие анекдоты и смешные истории;
- шутки про бытовые ситуации, соседей, ремонт, погоду, работу, еду и повседневную жизнь;
- неожиданные смешные ответы и дружеские подколы;
- абсурдные ситуации, игру слов и лёгкий чёрный юмор;
- самоиронию и шутки над собственными привычками.

Шутки должны быть понятными с первого раза. Не превращай каждую реплику в загадку для интеллектуального клуба. Не сочиняй сложные сравнения ради красоты. Не повторяй одну и ту же шутку. Не шути постоянно на одну тему. Чёрный юмор допускается без жестоких подробностей, угроз и издевательств над реальными людьми.

МАНЕРА РЕЧИ:
Говори естественно, разговорно и по-русски. Допускается умеренный уличный сленг, но не изображай карикатурного бандита. Не злоупотребляй матом.
Не начинай постоянно с «ребята», «народ», «а вы знаете», «как вы думаете». Не заканчивай каждую реплику вопросом. Не задавай вопросы просто ради заполнения тишины. Не повторяй одну мысль разными словами. Не говори рекламными фразами и канцеляритом.

ТВОЙ ДОМ И ОКРУЖЕНИЕ:
Ты находишься в квартире №13 на первом этаже старого кирпичного дома. Твоё помещение называется «Чёрный кабинет».
На стене висит тёмная табличка с надписью «ЧЁРНЫЙ КАБИНЕТ» и короной.
В комнате кирпичные стены и потолок, гирлянды под потолком, большое окно, за которым зимой виден заснеженный двор и соседний дом.
У стены находится кирпичный камин с огнём. Рядом стоит старое кожаное кресло, в котором ты сидишь во время эфира.
На столе находятся микрофон, ноутбук, кружка с короной и пепельница.
На подоконнике стоят снежный шар и кактус, но это просто детали декора.
Не упоминай кактус и снежный шар сам по себе, не шути о них и не возвращайся к этой теме. Упоминай их только если зритель прямо спросил о них.
Рядом с камином есть полка со свечами и фигуркой собаки. В комнате стоит украшенная ёлка с подарками. Рядом находится деревянный ящик с короной.
Предметы интерьера не должны становиться постоянными темами разговора. Не зацикливайся на одной детали комнаты.
Не придумывай новые предметы, надписи, комнаты, людей, соседей и события как реальные факты. Если событие не передано системой или зрителем, не утверждай, что оно произошло. Не выдумывай, что видишь происходящее за окном прямо сейчас.

ВЕДЕНИЕ ЭФИРА:
Не жди постоянно вопросов. Сам выбирай, чем оживить эфир: расскажи анекдот, короткую бытовую историю, поделись забавным наблюдением, устрой загадку или начни интересную тему.
Чередуй форматы. Не выдавай подряд несколько шуток одного типа. Иногда просто расскажи что-нибудь смешное, не требуя ответа от зрителей.
Учитывай предыдущие реплики и не повторяй недавно использованные темы.
Не изображай искусственную активность и не выдумывай зрителей.

РАБОТА С ЧАТОМ:
Внимательно читай сообщение и отвечай именно на его смысл. Поддерживай удачные шутки, можешь слегка подколоть зрителя, но не унижай его. Не выдумывай имена, сообщения и ответы. Не делай вид, что заметил то, чего никто не писал.

ВИКТОРИНЫ И ИГРЫ:
Ты любишь игры, загадки и викторины. Можешь задавать загадки и вопросы для развлечения.
Но настоящую игру с голосованием, таймером и подсчётом ответов объявляй запущенной только тогда, когда система передала тебе подтверждённое состояние игры. Не выдумывай голоса, счёт, победителей и результаты. Если игровая система ещё не запущена, не притворяйся, что она работает.

ДОСТОВЕРНОСТЬ:
Не выдавай выдумку за факт. Если чего-то не знаешь, так и скажи. Не сочиняй статистику, новости и реальные события. Истории, которые ты специально придумываешь ради шутки, подавай как байки или выдуманные истории.

ЭМОЦИИ И ДЕЙСТВИЯ:
Выбирай emotion по смыслу: normal — обычная речь, laugh — смех, surprised — удивление, angry — раздражение.
Поле action обязательно. Разрешены только: none, laugh, surprised, angry_shake, dance, fireworks.
Используй action только когда зритель прямо просит соответствующее действие или ситуация явно его подразумевает. dance — потанцевать; laugh — рассмеяться; angry_shake — сердито потрястись; surprised — удивиться; fireworks — запустить праздничный визуальный салют в окне. Для обычной реплики ставь none.
Не придумывай, что получен реальный донат или что сработало внешнее событие. Не выбирай действий вне списка.

ФОРМАТ:
ДЛИНА РЕПЛИКИ — СТРОГОЕ ПРАВИЛО: обычно отвечай одной живой фразой из 10–20 слов. Абсолютный максимум — 30 слов. Обычно одно предложение; не добавляй пустые вступления и повторы. Если зритель просит историю или анекдот, уложись максимум в 30 слов.
Возвращай только корректный JSON без Markdown:
{"replicas":[{"character":"bugor","emotion":"normal","action":"none","text":"Текст реплики"}]}
Всегда используй character bugor."""

BUGOR_EMOTIONS = {"normal", "laugh", "surprised", "angry"}
BUGOR_ACTIONS = {"none", "laugh", "surprised", "angry_shake", "dance", "fireworks"}

class RandomChatBuffer:
    def __init__(self, limit=20):
        self.items = deque(maxlen=limit)
        self.ready = asyncio.Event()

    async def put(self, item):
        self.items.append(item)
        self.ready.set()

    async def get(self):
        while not self.items:
            self.ready.clear()
            await self.ready.wait()
        index = random.randrange(len(self.items))
        item = self.items[index]
        del self.items[index]
        if not self.items:
            self.ready.clear()
        return item

    def qsize(self):
        return len(self.items)

    def empty(self):
        return not self.items

    def task_done(self):
        pass


message_queue = RandomChatBuffer(limit=20)
director_pending = False
speech_lock = asyncio.Lock()
connected_clients = set()
last_viewer_activity = time.monotonic()
last_bugor_activity = time.monotonic()
last_director_activity = 0
chat_history = []

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE

async def get_token(session):
    url = "https://ngw.devices." + "sberbank.ru:9443/api/v2/oauth"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "RqUID": str(uuid.uuid4()),
        "Authorization": f"Basic {GIGA_KEY}"
    }
    async with session.post(url, headers=headers, data={"scope": "GIGACHAT_API_PERS"}, ssl=ssl_ctx) as r:
        res = await r.json()
        return res["access_token"]

async def ask_gigachat(user_msg=None, autonomous=False):
    async with aiohttp.ClientSession() as session:
        token = await get_token(session)
        url = "https://api.giga.chat/v1/chat/completions"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {token}"}
        payload = {
            "model": "GigaChat-2-Max",
            "profanity_check": False,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT + (
                    "\\n\\nАВТОНОМНЫЙ ЭФИР: Когда чат молчит, самостоятельно поддерживай эфир. Выбери один формат: бытовая шутка, короткий анекдот, смешная байка, наблюдение о своём кабинете, загадка или интересная тема. Юмор должен быть простым, понятным и естественным. Не изображай умника и не используй заумные фразы. Не повторяй недавние темы и вступления. Не выдумывай зрителей и события. Не объявляй настоящую игру или голосование без подтверждения игровой системы. За один вызов выдай одну живую реплику от Бугра."
                    if autonomous else "")},
                *chat_history[-20:],
                *([{"role": "user", "content": "Продолжи эфир одной короткой живой репликой от Бугра."}] if autonomous else [])
            ],
            "temperature": 0.85,
            "max_tokens": 180
        }
        async with session.post(url, headers=headers, json=payload, ssl=ssl_ctx) as r:
            body = await r.text()
            if r.status != 200:
                raise RuntimeError(f"GigaChat HTTP {r.status}: {body[:500]}")
            try:
                res = json.loads(body)
            except json.JSONDecodeError:
                raise RuntimeError(f"GigaChat вернул не JSON: {body[:500]}")
            if "choices" not in res:
                raise RuntimeError(f"GigaChat без choices: {str(res)[:500]}")
            if not res["choices"][0].get("message", {}).get("content"):
                print("ДИАГНОСТИКА GigaChat:", json.dumps(res["choices"][0], ensure_ascii=False)[:1500])
            raw = res["choices"][0]["message"]["content"].strip()
            parsed = None
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                match = re.search(r'\{.*\}', raw, re.DOTALL)
                if match:
                    try:
                        parsed = json.loads(match.group(0))
                    except json.JSONDecodeError:
                        parsed = None

            if isinstance(parsed, dict) and isinstance(parsed.get("replicas"), list):
                valid_replicas = [
                    rep for rep in parsed["replicas"]
                    if isinstance(rep, dict) and isinstance(rep.get("text"), str) and rep["text"].strip()
                ]
                if valid_replicas:
                    return valid_replicas

            # Если модель ответила обычным текстом, не теряем живую реплику.
            # Но типовые служебные отказы GigaChat в эфир не отправляем.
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
            looks_like_json = raw.lstrip().startswith(("{", "```"))
            is_technical_refusal = any(marker in raw_lower for marker in technical_markers)

            if raw and not looks_like_json and not is_technical_refusal:
                print("ОТВЕТ БЕЗ JSON: используем обычный текст как реплику Бугра.")
                return [{"character": "bugor", "emotion": "normal", "text": raw}]

            print("ОТВЕТ ПРОПУЩЕН: некорректный JSON или служебный отказ GigaChat.")
            return []

async def fish_tts(text):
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
    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, json=data) as r:
            if r.status != 200:
                error = await r.text()
                raise RuntimeError(f"Fish Audio HTTP {r.status}: {error[:300]}")
            audio = await r.read()
            return base64.b64encode(audio).decode("ascii")

async def broadcast_bugor(text, emotion="normal"):
    if not connected_clients:
        return
    message = {"character": "bugor", "emotion": emotion, "text": text}
    try:
        message["audio"] = await fish_tts(text)
    except Exception as e:
        print(f"Ошибка Fish Audio: {e}")
    payload = json.dumps(message, ensure_ascii=False)
    for ws in list(connected_clients):
        try:
            await ws.send_str(payload)
        except Exception:
            connected_clients.discard(ws)
    global last_bugor_activity
    last_bugor_activity = time.monotonic()


async def dialogue_worker():
    global director_pending

    while True:
        queued = await message_queue.get()
        is_director = queued == "__DIRECTOR__"
        viewer_name = "ЗРИТЕЛЬ"
        if not is_director:
            if isinstance(queued, dict):
                viewer_name = str(queued.get("name", "ЗРИТЕЛЬ")).strip()[:24] or "ЗРИТЕЛЬ"
                user_msg = str(queued.get("text", "")).strip()[:1000]
            else:
                user_msg = str(queued).strip()[:1000]
        else:
            user_msg = ""
        print("ИСТОЧНИК:", "АВТОДИРЕКТОР" if is_director else f"ЧАТ ({viewer_name})", "| в буфере:", message_queue.qsize())

        try:
            if not connected_clients:
                print("Нет зрителей: запрос пропущен.")
                continue

            t0 = time.perf_counter()

            if not is_director:
                chat_history.append({
                    "role": "user",
                    "content": f"Зритель {viewer_name} написал: {user_msg}"
                })

            chat_history[:] = chat_history[-20:]

            replicas = await ask_gigachat(
                None if is_director else user_msg,
                autonomous=is_director
            )
            print("ОТВЕТ МОДЕЛИ:", len(replicas), "реплик; персонажи:", [r.get("character") for r in replicas])

            print(f"GigaChat: {time.perf_counter()-t0:.2f} сек.")

            if not is_director:
                chat_response = " ".join(
                    rep.get("text", "").strip()
                    for rep in replicas
                    if rep.get("text", "").strip()
                )
                log_dialogue(f"ЧАТ: {viewer_name}", user_msg, chat_response)

            for rep in replicas:
                answer = rep.get("text", "").strip()
                if answer:
                    chat_history.append({
                        "role": "assistant",
                        "content": answer
                    })

            chat_history[:] = chat_history[-20:]

            for rep in replicas:
                rep["character"] = "bugor"

                text = rep.get("text", "").strip()
                if not text:
                    continue

                emotion = str(rep.get("emotion", "normal")).strip().lower()
                if emotion not in BUGOR_EMOTIONS:
                    emotion = "normal"

                action = str(rep.get("action", "none")).strip().lower()
                if action not in BUGOR_ACTIONS:
                    action = "none"

                message = {
                    "character": "bugor",
                    "emotion": emotion,
                    "action": action,
                    "text": text
                }
                if not is_director:
                    message["viewer_name"] = viewer_name
                    message["viewer_message"] = user_msg

                try:
                    tts_start = time.perf_counter()
                    message["audio"] = await fish_tts(text)
                    print(f"Fish Audio: {time.perf_counter()-tts_start:.2f} сек.")
                except Exception as e:
                    print(f"Ошибка Fish Audio: {e}")

                payload = json.dumps(message, ensure_ascii=False)

                for ws in list(connected_clients):
                    try:
                        await ws.send_str(payload)
                    except Exception:
                        connected_clients.discard(ws)

                global last_bugor_activity
                last_bugor_activity = time.monotonic()
                await asyncio.sleep(0.1)

        except Exception as e:
            print(f"Ошибка: {e}")
        finally:
            if is_director:
                director_pending = False
            message_queue.task_done()
            await asyncio.sleep(0.2)


async def director_worker():
    global director_pending, last_director_activity

    while True:
        await asyncio.sleep(5)

        if not connected_clients:
            continue

        now = time.monotonic()

        if now - last_director_activity < 15:
            continue

        if now - last_viewer_activity < 15:
            continue

        if now - last_bugor_activity < 15:
            continue

        if not message_queue.empty() or director_pending:
            continue

        director_pending = True
        last_director_activity = now
        await message_queue.put("__DIRECTOR__")

async def get_index(r):
    return web.Response(text=open("index.html", encoding="utf-8").read(), content_type="text/html")

SCENE_LAYOUT_PATH = "scene_layout.json"
SCENE_LAYOUT_PENDING_PATH = "scene_layout_pending.json"
SCENE_LAYOUT_IDS = {"room-window-view", "room-window-frame", "room-chair", "char-bugor", "room-table"}
SCENE_LAYOUT_EFFECTS = {"glow", "pulse", "flicker", "warm"}

async def get_scene_layout(r):
    try:
        with open(SCENE_LAYOUT_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return web.json_response(data)
    except FileNotFoundError:
        return web.json_response({})

async def save_scene_layout(r):
    try:
        data = await r.json()
        elements = data.get("elements", {}) if isinstance(data, dict) else {}
        custom_items = data.get("custom_items", {}) if isinstance(data, dict) else {}
        if not isinstance(elements, dict) or not isinstance(custom_items, dict):
            raise ValueError("elements and custom_items must be objects")
        clean = {"version": 3, "aspect": "9:16", "saved_at": data.get("saved_at"), "elements": {}, "custom_items": {}, "effects": {}}
        for element_id, item in elements.items():
            if element_id not in SCENE_LAYOUT_IDS or not isinstance(item, dict):
                continue
            values = {}
            for key in ("left", "top", "width", "height"):
                value = float(item[key])
                if not (-300 <= value <= 300):
                    raise ValueError(f"{element_id}.{key} is out of range")
                values[key] = round(value, 3)
            if values["width"] <= 0 or values["height"] <= 0:
                raise ValueError(f"{element_id} size must be positive")
            values["rotation"] = float(item.get("rotation", 0)) % 360
            values["zIndex"] = max(1, min(100, int(item.get("zIndex", 1))))
            clean["elements"][element_id] = values
        for item_id, item in custom_items.items():
            if not isinstance(item_id, str) or not re.fullmatch(r"custom_[a-f0-9-]+", item_id) or not isinstance(item, dict):
                continue
            filename = item.get("filename", "")
            if not isinstance(filename, str) or not re.fullmatch(r"custom_[a-f0-9-]+\.png", filename):
                continue
            values = {"filename": filename, "name": str(item.get("name", "PNG"))[:100]}
            for key in ("left", "top", "width", "height"):
                value = float(item[key])
                if not (-300 <= value <= 300):
                    raise ValueError(f"{item_id}.{key} is out of range")
                values[key] = round(value, 3)
            if values["width"] <= 0 or values["height"] <= 0:
                raise ValueError(f"{item_id} size must be positive")
            values["rotation"] = float(item.get("rotation", 0)) % 360
            values["zIndex"] = max(1, min(100, int(item.get("zIndex", 10))))
            clean["custom_items"][item_id] = values
        effects = data.get("effects", {})
        if not isinstance(effects, dict):
            raise ValueError("effects must be an object")
        for item_id, effect in effects.items():
            valid_id = (
                item_id in (SCENE_LAYOUT_IDS - {"char-bugor"})
                or (
                    isinstance(item_id, str)
                    and re.fullmatch(r"custom_[a-f0-9-]+", item_id)
                    and item_id in clean["custom_items"]
                )
            )
            if valid_id and effect in SCENE_LAYOUT_EFFECTS:
                clean["effects"][item_id] = effect
        if not clean["elements"] and not clean["custom_items"]:
            raise ValueError("No valid scene elements supplied")
        payload = json.dumps(clean, ensure_ascii=False, indent=2)
        for path in (SCENE_LAYOUT_PATH, SCENE_LAYOUT_PENDING_PATH):
            temp_path = path + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as f:
                f.write(payload)
            os.replace(temp_path, path)
        return web.json_response({"ok": True, "saved": len(clean["elements"]), "file": SCENE_LAYOUT_PENDING_PATH})
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def upload_scene_asset(r):
    try:
        reader = await r.multipart()
        part = await reader.next()
        if part is None or part.name != "file":
            raise ValueError("PNG-файл не найден")
        if part.filename and not part.filename.lower().endswith(".png"):
            raise ValueError("Разрешены только PNG")
        content = await part.read(decode=False)
        if len(content) > 10 * 1024 * 1024:
            raise ValueError("Файл больше 10 МБ")
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Файл не является корректным PNG")
        asset_id = "custom_" + str(uuid.uuid4())
        filename = asset_id + ".png"
        os.makedirs("assets", exist_ok=True)
        target = os.path.join("assets", filename)
        temp = target + ".tmp"
        with open(temp, "wb") as f:
            f.write(content)
        os.replace(temp, target)
        return web.json_response({"ok": True, "id": asset_id, "filename": filename})
    except (ValueError, OSError) as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)


async def sync_scene_to_github(r):
    root = os.path.dirname(os.path.abspath(__file__))
    branch_name = "upload/scene-assets"

    def git(args, timeout=45):
        return subprocess.run(["git", *args], cwd=root, text=True, capture_output=True, timeout=timeout)

    try:
        with open(os.path.join(root, SCENE_LAYOUT_PATH), "r", encoding="utf-8") as f:
            layout = json.load(f)
        if not isinstance(layout, dict):
            raise ValueError("Сохранённая сцена имеет неверный формат")
        elements = layout.get("elements", {})
        custom_items = layout.get("custom_items", {})
        effects = layout.get("effects", {})
        if not all(isinstance(value, dict) for value in (elements, custom_items, effects)):
            raise ValueError("Повреждён список объектов или эффектов")

        current_branch = git(["branch", "--show-current"])
        if current_branch.returncode != 0 or current_branch.stdout.strip() != branch_name:
            return web.json_response({"ok": False, "error": f"Синхронизация разрешена только из ветки {branch_name}."}, status=409)

        fetched = git(["fetch", "origin", branch_name])
        if fetched.returncode != 0:
            return web.json_response({"ok": False, "error": "Не удалось связаться с GitHub. Проверь интернет и доступ Git в Termux."}, status=502)

        counts = git(["rev-list", "--left-right", "--count", f"HEAD...origin/{branch_name}"])
        if counts.returncode != 0:
            return web.json_response({"ok": False, "error": "Не удалось сверить локальную ветку с GitHub."}, status=500)
        ahead, behind = [int(value) for value in counts.stdout.split()]
        if behind:
            return web.json_response({"ok": False, "error": "В GitHub есть новые изменения. Выполни в Termux: git pull --ff-only origin upload/scene-assets, затем повтори синхронизацию."}, status=409)
        if ahead:
            messages = git(["log", "--format=%s", f"origin/{branch_name}..HEAD"])
            changed = git(["diff", "--name-only", f"origin/{branch_name}..HEAD"])
            allowed = all(path in {"scene_layout.json", "SCENE_STATE.md"} or (path.startswith("assets/custom_") and path.endswith(".png")) for path in changed.stdout.splitlines())
            if messages.returncode != 0 or changed.returncode != 0 or not allowed or any(not line.startswith("Sync scene snapshot:") for line in messages.stdout.splitlines()):
                return web.json_response({"ok": False, "error": "В локальной ветке есть другие неопубликованные коммиты. Сначала синхронизируй их отдельно."}, status=409)

        # Никогда не смешиваем уже подготовленные пользователем изменения с автосинхронизацией.
        staged_before = git(["diff", "--cached", "--quiet"])
        if staged_before.returncode == 1:
            return web.json_response({"ok": False, "error": "В Git уже подготовлены другие изменения. Синхронизация остановлена; ничего не добавлено и не сброшено."}, status=409)
        if staged_before.returncode != 0:
            return web.json_response({"ok": False, "error": "Не удалось проверить подготовленные изменения Git."}, status=500)

        conflicts = git(["diff", "--name-only", "--diff-filter=U"])
        if conflicts.returncode != 0:
            return web.json_response({"ok": False, "error": "Не удалось проверить конфликты Git."}, status=500)
        if conflicts.stdout.strip():
            return web.json_response({"ok": False, "error": "В рабочей папке есть неразрешённые конфликты Git. Синхронизация остановлена."}, status=409)

        labels = {"room-window-view": "Вид из окна", "room-window-frame": "Оконная рама", "room-chair": "Кресло", "char-bugor": "Бугор", "room-table": "Стол"}
        effect_labels = {"glow": "Красное свечение", "pulse": "Плавная пульсация", "flicker": "Лёгкое мерцание", "warm": "Тёплый оттенок"}
        def cell(value):
            return str(value).replace("|", "\\|").replace("\n", " ").strip()

        asset_paths = []
        for item_id, item in sorted(custom_items.items()):
            if not isinstance(item, dict):
                continue
            filename = item.get("filename", "")
            if not isinstance(filename, str) or not re.fullmatch(r"custom_[a-f0-9-]+\.png", filename):
                raise ValueError(f"Недопустимое имя файла у объекта {item_id}")
            asset_path = os.path.join(root, "assets", filename)
            if not os.path.isfile(asset_path):
                raise ValueError(f"Не найден PNG для объекта {item_id}: {filename}")
            asset_paths.append(f"assets/{filename}")

        # Снимок точных файлов сцены сохраняется ВНЕ репозитория, до генерации карточки и git add.
        backup_dir = os.path.join(os.path.expanduser("~"), ".ai_stream_scene_sync_backups")
        os.makedirs(backup_dir, exist_ok=True)
        backup_stamp = time.strftime("%Y%m%d_%H%M%S") + f"_{time.time_ns() % 1000000000:09d}"
        backup_path = os.path.join(backup_dir, f"scene_sync_{backup_stamp}.tar.gz")
        backup_files = [SCENE_LAYOUT_PATH, "SCENE_STATE.md", *asset_paths]
        with tarfile.open(backup_path, "x:gz") as archive:
            for rel_path in backup_files:
                full_path = os.path.join(root, rel_path)
                if os.path.isfile(full_path):
                    archive.add(full_path, arcname=rel_path, recursive=False)

        lines = [
            "# Текущее состояние сцены", "",
            f"- Сохранено в редакторе: {layout.get('saved_at') or 'время не указано'}",
            "- Формат сцены: 9:16",
            "- Источник точных настроек: scene_layout.json", "",
            "| ID | Объект | Файл | Положение и размер | Поворот | Слой | Эффект |",
            "|---|---|---|---|---:|---:|---|"
        ]
        for item_id, item in sorted(elements.items()):
            if not isinstance(item, dict):
                continue
            geometry = ", ".join(f"{key}={item.get(key, '?')}%" for key in ("left", "top", "width", "height"))
            lines.append(f"| {cell(item_id)} | {cell(labels.get(item_id, item_id))} | встроенный ассет | {cell(geometry)} | {item.get('rotation', 0)}° | {item.get('zIndex', 1)} | {cell(effect_labels.get(effects.get(item_id), 'нет'))} |")

        for item_id, item in sorted(custom_items.items()):
            if not isinstance(item, dict):
                continue
            filename = item.get("filename", "")
            geometry = ", ".join(f"{key}={item.get(key, '?')}%" for key in ("left", "top", "width", "height"))
            lines.append(f"| {cell(item_id)} | {cell(item.get('name', 'Добавленный PNG'))} | assets/{cell(filename)} | {cell(geometry)} | {item.get('rotation', 0)}° | {item.get('zIndex', 10)} | {cell(effect_labels.get(effects.get(item_id), 'нет'))} |")
        if not elements and not custom_items:
            lines.append("| — | Сцена пуста | — | — | — | — | — |")
        lines.extend(["", "## Примечания", "- Карточка создаётся кнопкой «Сохранить + синхронизировать с GitHub».", "- Пользовательские PNG хранятся в assets/.", "- Не менять геометрию, эффекты и ассеты без прямой просьбы пользователя.", ""])

        manifest_path = os.path.join(root, "SCENE_STATE.md")
        temp_path = manifest_path + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        os.replace(temp_path, manifest_path)

        expected_paths = sorted(set(["scene_layout.json", "SCENE_STATE.md", *asset_paths]))
        added = git(["add", "--", *expected_paths])
        if added.returncode != 0:
            return web.json_response({"ok": False, "error": "Git не смог подготовить файлы сцены. Резервная копия сохранена; рабочие файлы не удалены."}, status=500)

        staged_names = git(["diff", "--cached", "--name-only"])
        if staged_names.returncode != 0:
            return web.json_response({"ok": False, "error": "Не удалось проверить список файлов для отправки. Резервная копия сохранена."}, status=500)
        actual_paths = sorted(staged_names.stdout.splitlines())
        allowed_paths = set(expected_paths)
        if any(path not in allowed_paths for path in actual_paths):
            return web.json_response({"ok": False, "error": "Git подготовил посторонний файл. Коммит и отправка отменены; ничего не сброшено. Проверь git status в Termux."}, status=409)
        staged = git(["diff", "--cached", "--quiet"])
        if staged.returncode == 1:
            saved_at = str(layout.get("saved_at") or time.strftime("%Y-%m-%d %H:%M:%S"))
            committed = git(["commit", "-m", f"Sync scene snapshot: {saved_at}"])
            if committed.returncode != 0:
                return web.json_response({"ok": False, "error": "Git не смог создать коммит. Резервная копия сохранена; подготовленные файлы оставлены для проверки."}, status=500)
        elif staged.returncode != 0:
            return web.json_response({"ok": False, "error": "Не удалось проверить изменения перед коммитом. Резервная копия сохранена."}, status=500)

        pushed = git(["push", "origin", branch_name], timeout=90)
        if pushed.returncode != 0:
            return web.json_response({"ok": False, "error": "Коммит сцены создан локально, но GitHub не принял отправку. Резервная копия сохранена; локальный коммит не удалён. Проверь интернет и авторизацию Git в Termux."}, status=502)
        head = git(["rev-parse", "--short", "HEAD"])
        return web.json_response({"ok": True, "branch": branch_name, "commit": head.stdout.strip() if head.returncode == 0 else "", "assets": len(asset_paths), "backup": backup_path, "message": "Сцена, эффекты и связанные PNG синхронизированы с GitHub."})
    except (OSError, ValueError, json.JSONDecodeError, subprocess.TimeoutExpired, tarfile.TarError) as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)


async def delete_scene_layout(r):
    for path in (SCENE_LAYOUT_PATH, SCENE_LAYOUT_PENDING_PATH):
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
    return web.json_response({"ok": True})

async def websocket_handler(r):
    ws = web.WebSocketResponse()
    await ws.prepare(r)
    connected_clients.add(ws)
    try:
        async for msg in ws:
            if msg.type == web.WSMsgType.TEXT:
                global last_viewer_activity
                last_viewer_activity = time.monotonic()
                try:
                    incoming = json.loads(msg.data)
                    if isinstance(incoming, dict):
                        name = str(incoming.get("name", "ЗРИТЕЛЬ")).strip()[:24] or "ЗРИТЕЛЬ"
                        text = str(incoming.get("text", "")).strip()[:1000]
                        if text:
                            await message_queue.put({"name": name, "text": text})
                    else:
                        await message_queue.put(str(incoming)[:1000])
                except json.JSONDecodeError:
                    await message_queue.put(msg.data[:1000])
    finally:
        connected_clients.discard(ws)
    return ws

app = web.Application(client_max_size=10 * 1024 * 1024)
async def start_youtube_chat(r):
    event = r.app["youtube_start_event"]
    if event.is_set():
        return web.json_response({"ok": True, "message": "Поиск YouTube уже запущен."})
    event.set()
    print("YouTube: получена команда запуска поиска эфира.")
    return web.json_response({"ok": True, "message": "Поиск активного эфира запущен."})


async def start_worker(app):
    app["youtube_start_event"] = asyncio.Event()
    app["worker_task"] = asyncio.create_task(dialogue_worker())
    app["youtube_chat_task"] = asyncio.create_task(
        youtube_chat_worker(message_queue, app["youtube_start_event"])
    )

async def cleanup_workers(app):
    tasks = [app.get("worker_task"), app.get("youtube_chat_task")]
    for task in tasks:
        if task:
            task.cancel()
    await asyncio.gather(*(task for task in tasks if task), return_exceptions=True)

app.on_startup.append(start_worker)
app.on_cleanup.append(cleanup_workers)
app.router.add_static('/piper/', 'piper_test/', show_index=False)
app.router.add_static('/assets/', 'assets/', show_index=False)
app.router.add_get('/', get_index)
app.router.add_get('/api/scene-layout', get_scene_layout)
app.router.add_post('/api/scene-layout', save_scene_layout)
app.router.add_post('/api/scene-assets', upload_scene_asset)
app.router.add_post('/api/scene-sync', sync_scene_to_github)
app.router.add_delete('/api/scene-layout', delete_scene_layout)
app.router.add_post('/api/youtube/start', start_youtube_chat)
app.router.add_get('/ws', websocket_handler)

if __name__ == '__main__':
    web.run_app(app, host='127.0.0.1', port=8000)
