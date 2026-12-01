# WORKLOG - DevFlow-AI

## 当前快照

- 2026-12-01: 已提交并推送至 origin/main（2026-12-01，c37baf7..61cc9da，推送前已按值核验无 API key / base URL）：`aa40324` fix(backend) 子进程 UTF-8 解码 + SQLite WAL/busy_timeout + safety_agent 类型收紧；docs 提交（学习笔记/tutorial/codes/04 练习脚本/WORKLOG；本条随该提交入库，哈希见 git log）。相关测试子集 56 passed。`scripts/_run_bom.ps1` 已于 2026-12-01 删除（未跟踪的 start_rag.ps1 副本，内容相同、仅多一个 UTF-8 BOM，疑为测试 BOM 的临时文件）。2026-12-01 敏感信息核验（按 .env 实际值全库精确搜索，值未打印）：LLM/Embedding API key 从未进入任何提交；网关 base URL 仅曾存在于 amend 前的两个不可达对象（479bc42/137b6ba），已用 reflog expire + gc 清除。2026-12-01 已将「交接注意」中的内网网关 IP 脱敏（地址不记录）。
- 2026-11-30: 测试模式 + LLM 已启用（start_rag.ps1 -UseConfiguredLLM）验证通过：后端 8000（PID 19800）、前端 3000（PID 22912）；embedding 仍为 deterministic（零 API 调用）；generation.llm_configured=true（model=glm-5.4），端到端 /ask 已用真实 LLM 回答（3 个证据源）。用户已导入 lychee22/Dev-flow-agent（65 分段）。
- 2026-11-30: 已核查主对话框回复为「SSE 伪流式」：传输层是 text/event-stream，但 LLM 用 ainvoke 一次性返回，再按 36 字切片发 delta；issues/PR/CI 的 analyze/stream 才是真流式（chat_text_stream, stream=True）。无代码改动。
- 2026-11-30: 已完成生产就绪审计（只读，无代码改动）：结论「高级课程/演示级，非生产级」。硬门槛：无真实鉴权（ensure_demo_user 自动 owner，99 路由仅 24 挂装饰性依赖、无限流）、无 Alembic 迁移（create_all）、Fernet key 由 SHA-256 派生、仅 basicConfig 日志、git 仅 2 次提交。pytest 241/244 通过（3 个 embedding/eval 断言失败，疑环境相关）；tsc 通过。
- 2026-11-30: 课程学习辅助进行中（4.1 Tool Calling 延伸到安全架构）；已复核 _risky_action 词表；新增一条后续拓展方向记录。无代码改动。

## 进行中任务

- [2026-11-26] DevFlow AI 课程学习辅助（新约定）— 用户逐章学习飞书 wiki，Codex 检验理解并核对项目代码。文档备份：%TEMP%\feishu-wiki-4.1.txt。

- [2026-11-30][拓展方向，未开始] SafetyAgent 语义层升级（L2）：为三类风险（comment / create_issue / write_back）各写标准描述句建向量库，用户输入 embedding 超阈值即路由进 safety_agent.classify_action_risk，解决「同步到 issue」类换说法漏判；裁决（Policy Engine）与人工确认（ActionDraft）层保持不变。属纵深防御（Defense in Depth）的检测层增强。待课程学习推进后再实施。

## 易变环境状态

- （2026-11-30，已验证）DevFlow AI 测试模式 + UseConfiguredLLM 运行中：后端 PID 19800（端口 8000）、前端 PID 22912（端口 3000）；停止：Stop-Process -Id 19800,22912。演示库 .data/devflow-local-demo.db（与 backend/.data/devflow.db 相互独立）。注意：start_rag.ps1 每次运行会重建演示仓库 course-demo/devflow-sample-api（id 会变），用户自建仓库不受影响。
- （2026-11-26，未验证时效）kimi-webbridge 守护进程 127.0.0.1:10086；wiki 标签页 tabId=1573211694（借用未关闭）。

## 交接注意

- 已验证（2026-11-30）：.env 的 LLM 配置为网关（内网地址，不记录）、模型 glm-5.4（key 不记录），最小请求实测 HTTP 200 可用；测试模式脚本默认清空 LLM_API_KEY，必须加 -UseConfiguredLLM 才启用大模型。

- 已验证（2026-11-30）：导入仓库的 RAG 配置默认 score_threshold_enabled=true / 0.8，deterministic 向量分数达不到会把全部候选过滤掉（pipeline 实测 score_threshold 3→0，answer_gate=insufficient_evidence）；已对 lychee22/Dev-flow-agent（repo id a3f24c7f-2ca2-46a1-b220-8dbf98dfac32）PATCH 关闭阈值。检查 LLM 可用性：GET /api/rag/{repo_id}/status 看 generation.llm_configured。

- 已验证（2026-11-30）：scripts/start_rag.ps1 为 UTF-8 无 BOM 编码，必须用 PowerShell 7（pwsh）运行；Windows PowerShell 5.1（powershell.exe）按 ANSI 解析中文会乱码并解析失败。脚本已硬编码 EMBEDDING_PROVIDER=deterministic / MODEL=deterministic-demo / DIMENSIONS=128 / MILVUS_ENABLED=false，测试模式不需要配置 embedding 模型或 API key。
- 飞书 wiki 匿名抓取不可用（重定向登录页），需走浏览器登录会话（kimi-webbridge）。

- SafetyAgent 已验证结论（2026-11-26）：backend/app/services/agents/safety_agent.py，关键词启发式风险分级；经 chat.py 注册为工具 safety_agent.classify_action_risk，写入类动作只生成草稿并持久化 ActionDraft。

- 已验证（2026-11-30）生产就绪审计证据：鉴权壳 `services/permissions.py`（`require_permission`→`ensure_demo_user` 取首个用户/自动建 `demo-owner`，无登录/token/session）；`main.py` L87-88 注释「课程项目默认自动建表」+ `create_all`，requirements 有 alembic 但无 migrations 目录；`core/security.py` 自注「适合课程项目，不适合生产环境」；`core/logging.py` 仅 `basicConfig`，无 Sentry/OTel/metrics；git log 仅 2 次提交（最近 2026-11-04）；巨型文件 page.tsx 5972 行 / chat_agent.py 2066 / chat.py 1828；FastAPI `on_event` 已弃用；compose 默认弱口令（具体值不记录）。加分项：workspace 路径穿越防护（chat.py L443-445）、webhook HMAC sha256 compare_digest、git 子进程列表参数+timeout、Bearer 日志脱敏、写操作仅生成 ActionDraft、循环护栏。pytest 实测 241 passed / 3 failed（test_eval_runner 1 + test_rag_source_policy 2，均为 embedding upserts=0 / status=partial，疑本机 embedding/judge 配置，未深究）；`tsc --noEmit` exit 0。全部 md/txt 无「玩具/toy/production-ready」字样。
- 已验证（2026-11-30）：主对话 `/api/chat/stream` 为伪流式。
链路：chat.py `_conversation_sse` → `ChatAgent.run_stream`（chat_agent.py）→ `tool_model.ainvoke(messages)`（L460/483，一次性完整响应）→ `_final_from_observations` 同样 `ainvoke`（L1364）→ `_stream_answer` → `_chunk_text(size=36)`（L2052-2059）切片发 `delta`，无 sleep，答案就绪后瞬间连发；`/api/chat/plan/execute/stream` 同理按 48 字切片（chat.py L1552）。前端 lib/api.ts `apiPostStream` 用 getReader 真读流，page.tsx L2171 同步追加 delta。真流式仅存在于 issues/PR/CI 的 `analyze/stream`（routes 内调用 `LLMClient.chat_text_stream`，client.py L67-98，`"stream": True`）。若要改真流式需把 ChatAgent 的 LangGraph 节点改为 `astream` 并处理 tool_calls 增量，属较大改动。
- 已验证（2026-11-30）：chat.py 的 _risky_action 词表
（comment/reply/post、create issue/new issue、send、close issue/label/write）均不命中「同步到 issue」类表述，漏判结论成立；SafetyAgent 关键词表同样不命中。

- 记录仅供定位，事实以现场核查为准；区分已验证/未验证；不记录密码、密钥、客户数据。

## 历史记录

- [2026-11-26] 已完成：读取 4.1｜Tool Calling 与 Function Call 全文（13291 字符，已验证，存至 %TEMP%）。
