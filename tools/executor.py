import asyncio
from .registry import registry


async def execute_tool(name: str, arguments: dict) -> str:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, registry.execute, name, arguments)
