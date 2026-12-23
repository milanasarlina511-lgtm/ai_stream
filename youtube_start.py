import asyncio
import aiohttp


SERVER_URL = "http://127.0.0.1:8001/api/youtube/start"


async def main():
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(SERVER_URL, timeout=5) as response:
                data = await response.json(content_type=None)
                if response.status == 200 and data.get("ok"):
                    print(data.get("message", "Команда запуска отправлена."))
                else:
                    print(f"Сервер ответил с ошибкой HTTP {response.status}: {data}")
    except aiohttp.ClientError:
        print("Не удалось связаться с сервером. Сначала запустите main.py на порту 8001.")
    except asyncio.TimeoutError:
        print("Сервер не ответил за 5 секунд.")


if __name__ == "__main__":
    asyncio.run(main())
