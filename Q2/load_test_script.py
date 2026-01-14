import asyncio
import aiohttp
import random
import time

URL = "http://localhost:8000/event"


async def send_event(session, i):
    payload = {
        "user_id": random.randint(1, 100000),
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "metadata": {"click": i, "page": "home"}
    }
    async with session.post(URL, json=payload) as resp:
        await resp.text()


async def main():
    async with aiohttp.ClientSession() as session:
        tasks = [send_event(session, i) for i in range(1000)]
        await asyncio.gather(*tasks)

asyncio.run(main())
