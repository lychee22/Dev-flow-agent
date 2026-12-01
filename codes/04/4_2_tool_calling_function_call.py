import io
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from pydantic import SecretStr


# TextIO 协议未声明 reconfigure；用 isinstance 收窄到 TextIOWrapper 后再调用。
if isinstance(sys.stdout, io.TextIOWrapper):
    sys.stdout.reconfigure(encoding="utf-8")

_ = load_dotenv(Path(__file__).with_name(".env"))

BASE_URL = os.getenv("BASE_URL") or os.getenv("LLM_BASE_URL") or ""
MODEL = os.getenv("MODEL") or os.getenv("LLM_MODEL") or ""
API_KEY = os.getenv("API_KEY") or os.getenv("LLM_API_KEY") or ""


@tool
def get_current_system_time() -> str:
    """获取当前运行这段 Python 程序的系统时间。

    适合用户询问现在几点、今天日期、当前时间、系统当前时间，或需要带时区信息的当前时间时使用。
    """
    now = datetime.now().astimezone()
    return json.dumps(
        {
            "iso_time": now.isoformat(timespec="seconds"),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "timezone": now.tzname(),
            "utc_offset": now.strftime("%z"),
        },
        ensure_ascii=False,
    )


def require_env() -> None:
    missing: list[str] = []
    if not BASE_URL:
        missing.append("BASE_URL")
    if not MODEL:
        missing.append("MODEL")
    if not API_KEY:
        missing.append("API_KEY")
    if missing:
        raise RuntimeError(
            f"请先在当前脚本目录的 .env 中配置 DeepSeek 模型连接信息：{', '.join(missing)}"
        )


def main() -> None:
    require_env()

    tools = [get_current_system_time]
    tool_by_name = {item.name: item for item in tools}

    model = ChatOpenAI(
        model=MODEL,
        api_key=SecretStr(API_KEY),
        base_url=BASE_URL,
        temperature=0,
    )
    model_with_tools = model.bind_tools(tools)

    messages: list[BaseMessage] = [
        SystemMessage(
            content=(
                "你是一个严谨的时间助手。"
                "当用户询问当前时间、今天日期或系统时间时，必须调用 get_current_system_time 工具。"
                "不要凭记忆猜测当前时间。"
                "最终回答只能基于工具返回字段，不要推断系统时钟的同步机制。"
            )
        ),
        HumanMessage(content="请告诉我当前系统时间，并说明这个时间来自哪里。"),
    ]

    ai_message = model_with_tools.invoke(messages)
    print("\n=== 模型想调用的工具 ===")
    print(json.dumps(ai_message.tool_calls, ensure_ascii=False, indent=2))

    if not ai_message.tool_calls:
        print("\n模型没有请求工具，直接回答：")
        print(ai_message.content)
        return

    messages.append(ai_message)
    for tool_call in ai_message.tool_calls:
        tool_name = tool_call["name"]
        if tool_name not in tool_by_name:
            raise RuntimeError(f"模型请求了未注册的工具：{tool_name}")

        tool_result_message = tool_by_name[tool_name].invoke(tool_call)
        messages.append(tool_result_message)
        print("\n=== 工具返回结果 ===")
        print(tool_result_message.content)

    final_message = model_with_tools.invoke(messages)
    print("\n=== 工具结果交回模型后的最终回答 ===")
    print(final_message.content)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("运行失败，请先检查当前脚本目录的 .env 里的模型配置。")
        print(str(exc))
