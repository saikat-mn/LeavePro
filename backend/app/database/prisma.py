from contextlib import asynccontextmanager
from datetime import timedelta
from typing import AsyncGenerator

from dotenv import load_dotenv

load_dotenv()

from app.generated.prisma import Prisma, Json


class OLMSPrisma(Prisma):
    """Prisma client with extended interactive transaction timeouts for remote Postgres."""

    def tx(
        self,
        *,
        max_wait: int | timedelta = timedelta(seconds=10),
        timeout: int | timedelta = timedelta(seconds=30),
    ):
        return super().tx(max_wait=max_wait, timeout=timeout)


db: Prisma = OLMSPrisma()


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
