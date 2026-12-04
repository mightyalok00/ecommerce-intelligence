import json
import os
import sys
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


SERVER_PATH = Path(__file__).resolve().parents[1] / "mcp_server" / "mysql_server.py"


async def run_report(tool, arguments):
    # Forward only the MySQL settings needed by the child process.
    settings = {key: value for key, value in os.environ.items() if key.startswith("RETAIL_MCP_MYSQL_")}
    server = StdioServerParameters(command=sys.executable, args=[str(SERVER_PATH)], env=settings)
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=15)) as session:
            await session.initialize()
            result = await session.call_tool(tool, arguments)
    if result.isError:
        raise RuntimeError("The MCP report could not be read.")
    if result.structuredContent is not None:
        return result.structuredContent["result"]
    return [json.loads(item.text) for item in result.content if item.type == "text"]
