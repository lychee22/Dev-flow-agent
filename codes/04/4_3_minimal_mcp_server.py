from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from pathlib import Path
from typing import Sequence

# MCP SDK 是可选依赖：运行时由 try/except 给出安装提示；
# 静态分析器无法识别这层保护，故对这些 import 精确关闭 reportMissingImports。
try:
    from mcp import ClientSession, StdioServerParameters  # pyright: ignore[reportMissingImports]
    from mcp.client.stdio import stdio_client  # pyright: ignore[reportMissingImports]
    from mcp.server.fastmcp import FastMCP  # pyright: ignore[reportMissingImports]
except ModuleNotFoundError as exc:
    raise SystemExit(
        "缺少 MCP Python SDK。请先安装依赖：\n"
        'python -m pip install "mcp[cli]>=1.2.0,<2"\n'
    ) from exc


logging.getLogger("mcp").setLevel(logging.WARNING)

mcp = FastMCP("calculator")


@mcp.tool()
def add_numbers(a: float, b: float) -> str:
    """计算两个数字的和。

    Args:
        a: 第一个数字。
        b: 第二个数字。
    """
    return f"{a:g} + {b:g} = {a + b:g}"


@mcp.resource("course://mcp/calculator")
def calculator_notes() -> str:
    """返回课程里用来理解 MCP Server 的只读资料。"""
    return (
        "这个 MCP Server 暴露了一个 add_numbers 工具。"
        "Host 通过 MCP Client 启动它、发现工具、转发调用，再把结果交回模型上下文。"
    )


def run_server() -> None:
    mcp.run(transport="stdio")


def _content_text(items: Sequence[object]) -> str:
    texts: list[str] = []
    for item in items:
        text = getattr(item, "text", None)
        if text:
            texts.append(str(text))
    return "\n".join(texts)


async def probe_server() -> None:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[str(Path(__file__).resolve()), "--server"],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("可用工具：", ", ".join(tool.name for tool in tools.tools))

            result = await session.call_tool("add_numbers", {"a": 25, "b": 17})
            print("工具返回：", _content_text(result.content))

            resources = await session.list_resources()
            print("可用资源：", ", ".join(str(resource.uri) for resource in resources.resources))

            notes = await session.read_resource("course://mcp/calculator")
            print("资源内容：", _content_text(notes.contents))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Minimal MCP calculator server for the DevFlow AI course.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--server", action="store_true", help="Run as an MCP stdio server.")
    mode.add_argument("--probe", action="store_true", help="Start the server and call it with an MCP client.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.probe:
        asyncio.run(probe_server())
        return
    run_server()


if __name__ == "__main__":
    main()
