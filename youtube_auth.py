import asyncio
import base64
import hashlib
import json
import os
import secrets
import socket
import time
from urllib.parse import urlencode

import aiohttp
from aiohttp import web


CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SCOPE = "https://www.googleapis.com/auth/youtube.readonly"


async def main():
    if not os.path.exists(CREDENTIALS_FILE):
        raise SystemExit("Не найден credentials.json в папке проекта.")

    with open(CREDENTIALS_FILE, "r", encoding="utf-8") as file:
        credentials = json.load(file).get("installed")

    if not credentials:
        raise SystemExit("В credentials.json нет раздела installed. Нужен OAuth-клиент типа Desktop app.")

    client_id = credentials.get("client_id")
    client_secret = credentials.get("client_secret")
    if not client_id or not client_secret:
        raise SystemExit("В credentials.json не хватает client_id или client_secret.")

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    redirect_uri = f"http://localhost:{port}"
    state = secrets.token_urlsafe(32)
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")

    finished = asyncio.Event()
    result = {"ok": False}

    async def callback(request):
        if request.query.get("error"):
            result["error"] = request.query.get("error")
            finished.set()
            return web.Response(text="Google не выдал разрешение. Вернись в Termux.")

        if request.query.get("state") != state:
            return web.Response(status=400, text="Проверка безопасности не пройдена. Закрой страницу.")

        code = request.query.get("code")
        if not code:
            return web.Response(status=400, text="Google не вернул код авторизации.")

        payload = {
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
            "code_verifier": verifier,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(TOKEN_URL, data=payload, timeout=30) as response:
                    token_data = await response.json(content_type=None)
                    if response.status != 200:
                        result["error"] = token_data.get("error_description") or token_data.get("error") or f"HTTP {response.status}"
                        finished.set()
                        return web.Response(status=400, text="Не удалось получить токен. Вернись в Termux и посмотри сообщение об ошибке.")

            token_data["created_at"] = int(time.time())
            temporary = TOKEN_FILE + ".tmp"
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(token_data, file, ensure_ascii=False, indent=2)
            os.chmod(temporary, 0o600)
            os.replace(temporary, TOKEN_FILE)
            result["ok"] = True
            finished.set()
            return web.Response(text="Google подключён. Вернись в Termux, эту страницу можно закрыть.")
        except Exception as error:
            result["error"] = str(error)
            finished.set()
            return web.Response(status=500, text="Ошибка при обмене кода. Вернись в Termux.")

    app = web.Application()
    app.router.add_get("/", callback)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", port)
    await site.start()

    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    print("\nОткрой эту ссылку в браузере и выбери нужный YouTube-аккаунт:\n")
    print(AUTH_URL + "?" + urlencode(params))
    print("\nПосле подтверждения вернись сюда. Не отправляй ссылку или токены кому-либо.\n")

    try:
        await finished.wait()
    finally:
        await runner.cleanup()

    if result["ok"]:
        print("УСПЕХ: авторизация сохранена в token.json. Файл закрыт правами доступа 600.")
    else:
        print("ОШИБКА АВТОРИЗАЦИИ:", result.get("error", "неизвестная ошибка"))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nАвторизация отменена.")
