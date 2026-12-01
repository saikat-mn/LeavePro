from contextlib import asynccontextmanager
from typing import AsyncGenerator

from dotenv import load_dotenv

load_dotenv()

from app.generated.prisma import Prisma, Json


db = Prisma()


async def connect_db() -> None:
    if not db.is_connected():
        await db.connect()


async def disconnect_db() -> None:
    if db.is_connected():
        await db.disconnect()


async def get_db() -> AsyncGenerator[Prisma, None]:
    if not db.is_connected():
        await db.connect()
    yield db


__all__ = ["db", "Json", "Prisma", "connect_db", "disconnect_db", "get_db"]
