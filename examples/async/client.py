import asyncio
from bangladesh_sdk import AsyncBangladesh


async def main() -> None:
    async with AsyncBangladesh(
        base_url="https://api.example.test", offline=False
    ) as bd:
        print(await bd.country.get())


if __name__ == "__main__":
    asyncio.run(main())
