import asyncio
import json
import os
import time

import aiohttp


TOKEN_FILE = "token.json"
CREDENTIALS_FILE = "credentials.json"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API_BASE = "https://youtube.googleapis.com/youtube/v3"
BROADCAST_CHECK_SECONDS = 60
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)


class YouTubeAPIError(Exception):
    def __init__(self, status, reason, message):
        super().__init__(message)
        self.status = status
        self.reason = reason


def read_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_token(data):
    temporary = TOKEN_FILE + ".tmp"
    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    os.chmod(temporary, 0o600)
    os.replace(temporary, TOKEN_FILE)
    os.chmod(TOKEN_FILE, 0o600)


async def get_access_token(session, force_refresh=False):
    token = read_json(TOKEN_FILE)
    expires_at = int(token.get("created_at", 0)) + int(token.get("expires_in", 0))

    if not force_refresh and token.get("access_token") and time.time() < expires_at - 60:
        return token["access_token"]

    credentials = read_json(CREDENTIALS_FILE).get("installed", {})
    refresh_token = token.get("refresh_token")
    if not refresh_token:
        raise RuntimeError("В token.json нет refresh_token. Повторите авторизацию через youtube_auth.py.")

    payload = {
        "client_id": credentials.get("client_id", ""),
        "client_secret": credentials.get("client_secret", ""),
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }

    async with session.post(TOKEN_URL, data=payload) as response:
        data = await response.json(content_type=None)
        if response.status != 200:
            raise RuntimeError(
                "Google не обновил токен: " +
                str(data.get("error_description") or data.get("error") or response.status)
            )

    token.update(data)
    token["refresh_token"] = data.get("refresh_token") or refresh_token
    token["created_at"] = int(time.time())
    save_token(token)
    return token["access_token"]


async def youtube_get(session, endpoint, params):
    url = f"{API_BASE}/{endpoint}"
    for attempt in range(2):
        access_token = await get_access_token(session, force_refresh=(attempt == 1))
        headers = {"Authorization": f"Bearer {access_token}"}
        async with session.get(url, params=params, headers=headers) as response:
            data = await response.json(content_type=None)
            if response.status == 401 and attempt == 0:
                continue
            if response.status != 200:
                error = data.get("error", {})
                details = error.get("errors", [{}])
                reason = details[0].get("reason", "") if details else ""
                raise YouTubeAPIError(
                    response.status,
                    reason,
                    error.get("message", f"YouTube API HTTP {response.status}")
                )
            return data
    raise RuntimeError("Не удалось обновить авторизацию YouTube.")


async def find_active_chat(session):
    data = await youtube_get(
        session,
        "liveBroadcasts",
        {
            "part": "snippet",
            "broadcastStatus": "active",
            "broadcastType": "all",
            "maxResults": 10,
        },
    )
    for broadcast in data.get("items", []):
        chat_id = broadcast.get("snippet", {}).get("liveChatId")
        if chat_id:
            return chat_id
    return None


async def read_live_chat(session, queue, live_chat_id):
    params = {
        "liveChatId": live_chat_id,
        "part": "snippet,authorDetails",
        "maxResults": 200,
    }

    # Первый ответ содержит недавнюю историю. Берём его pageToken,
    # но не отправляем старые сообщения Бугру.
    data = await youtube_get(session, "liveChat/messages", params)
    page_token = data.get("nextPageToken")
    interval_ms = max(1000, int(data.get("pollingIntervalMillis", 5000)))

    if data.get("offlineAt"):
        print("YouTube: эфир уже завершён.")
        return

    print("YouTube: чат активен. Читаю только новые сообщения.")

    while page_token:
        await asyncio.sleep(interval_ms / 1000)
        params["pageToken"] = page_token
        data = await youtube_get(session, "liveChat/messages", params)

        if data.get("offlineAt"):
            print("YouTube: эфир завершён, чтение чата остановлено.")
            return

        for item in data.get("items", []):
            snippet = item.get("snippet", {})
            if snippet.get("type") != "textMessageEvent":
                continue

            message = snippet.get("textMessageDetails", {}).get("messageText", "").strip()
            author = item.get("authorDetails", {}).get("displayName", "ЗРИТЕЛЬ").strip()
            if message:
                await queue.put({
                    "name": author[:24] or "ЗРИТЕЛЬ",
                    "text": message[:1000],
                })
                print(f"YouTube чат: {author}: {message[:160]}")

        page_token = data.get("nextPageToken")
        interval_ms = max(1000, int(data.get("pollingIntervalMillis", interval_ms)))


async def youtube_chat_worker(queue, start_event):
    print("YouTube: ожидание команды запуска. Для старта выполните: python youtube_start.py")
    async with aiohttp.ClientSession(timeout=REQUEST_TIMEOUT) as session:
        while True:
            await start_event.wait()
            try:
                while start_event.is_set():
                    live_chat_id = await find_active_chat(session)
                    if not live_chat_id:
                        print("YouTube: активного эфира пока нет, повторная проверка через 60 секунд.")
                        await asyncio.sleep(BROADCAST_CHECK_SECONDS)
                        continue

                    print("YouTube: найден активный эфир, подключаю чат.")
                    await read_live_chat(session, queue, live_chat_id)
                    print("YouTube: поиск остановлен. Для следующего эфира запустите python youtube_start.py.")
                    start_event.clear()

            except YouTubeAPIError as error:
                if error.reason in ("liveChatEnded", "liveChatDisabled", "liveChatNotFound"):
                    print(f"YouTube: чат завершён или недоступен ({error.reason}). Ожидаю новую команду запуска.")
                    start_event.clear()
                else:
                    print(f"YouTube API: HTTP {error.status}, {error.reason}: {error}")
                    await asyncio.sleep(30)

            except asyncio.CancelledError:
                print("YouTube: слушатель остановлен.")
                raise

            except Exception as error:
                print(f"YouTube: ошибка слушателя: {error}")
                await asyncio.sleep(30)
