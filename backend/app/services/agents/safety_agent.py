from typing import Any, cast

from app.schemas.analysis import SafetyOutput # 这里引入的是输出结果的类型
from app.services.agents.base import BaseAgent


class SafetyAgent(BaseAgent):
    name: str = "safety_agent"
    description: str = "检查某个操作是否需要人工确认。"
    available_tools: list[str] = ["classify_action_risk"]

    async def run(self, input_data: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
        # 用 cast 将 Any 显式收窄为 str，消除 reportAny（运行时仍需 isinstance 兜底）
        action_value = cast(object, input_data.get("action", ""))
        action: str = action_value.lower() if isinstance(action_value, str) else ""
        risky = any(
            token in action
            for token in [
                "comment",
                "create_issue",
                "label",
                "close_issue",
                "send_report",
                "write",
                "post",
                "send",
                "评论",
                "创建",
                "新建",
                "发给",
                "发送",
                "改标签",
                "关闭",
                "写回",
            ]
        )
        return SafetyOutput(
            requires_confirmation=risky,
            risk_level="medium" if risky else "low",
            reason="MVP 阶段所有外部写操作只生成草稿。" if risky else "只读分析操作不需要人工确认。",
            draft=input_data.get("draft"),
        ).model_dump()
