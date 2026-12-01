# DevFlow AI 学习笔记 —— Agent 应用学习进度与理解

> 用途：记录我学习 agent 应用开发的进度、理解和疑问。以 DevFlow AI 作为参考案例，一边读源码一边提炼可迁移的设计。
> 维护约定：每学完一个模块，更新「学习进度表」的状态和「一句话理解」；疑问写进「问题与困惑清单」，解决后标记 ✅ 并写上结论。

- 最近更新：2026-11-27
- 当前阶段：**已通读架构文档与应用入口，正在逐模块深入核心链路**

---

## 0. 怎么用这份笔记

| 我想做什么 | 看哪一节 |
|---|---|
| 知道自己学到哪了、下一步学什么 | §1 学习进度表 |
| 快速回忆项目整体长什么样 | §2 项目全景图 |
| 深入某个模块的设计 | §3 模块理解（按层组织） |
| 自己做 agent 项目时找参考 | §4 可迁移的设计模式 / §5 动手做项目的参考清单 |
| 回顾没想明白的问题 | §6 问题与困惑清单 |
| 记录一次具体的学习/实验 | §7 学习日志 |

---

## 1. 学习进度表

状态说明：✅ 已理解并能复述 ｜ 🟡 读过但还有疑问 ｜ ⬜ 未开始 ｜ 🔧 待动手验证（跑起来/改代码验证）

### 1.1 整体进度

| # | 模块 | 关键文件 | 状态 | 一句话理解（学完填） |
|---|---|---|---|---|
| 1 | 项目全景与架构文档 | `docs/architecture/*.md`、`backend/app/main.py` | ✅ | 多 Agent 工程助手：ChatAgent 用原生工具调用做总调度，专项 Agent 各管一块，写操作只出草稿 |
| 2 | ChatAgent 主循环（LangGraph） | `services/agents/chat_agent.py` | 🟡 | 3 节点图：model_decision ⇄ tool_action → max_steps_stop；模型自己决定调哪个工具 |
| 3 | 工具注册与实现 | `api/routes/chat.py` `_build_conversation_tools` | 🟡 | 14 个工具用 dict 注册，每个工具是一个 `async (input, context) -> dict` 闭包 |
| 4 | 专项 Agent（Issue / PR / CI / 报告） | `services/agents/*_agent.py`、`llm/prompts.py` | 🟡 | 共享「先结论再 WHY、不硬猜、写操作只出草稿」的元规则，输出结构化 JSON |
| 5 | 多 Agent 工作流编排 | `services/agents/workflow_orchestrator.py`、`planner/observer/synthesis_agent.py` | 🟡 | Planner 出 DAG → 并行执行 ready 任务 → Observer 找问题 → 最多重规划 2 次 → Synthesis 出备忘录 |
| 6 | 记忆系统（短/长期、MCP） | `services/chat_memory.py`、`memory_hub.py`、`mcp/memory_server.py` | 🟡 | 三层表（ChatMessage/ChatSession/ThreadMemory/ConversationMemory）+ 三个 MCP 工具；预取策略按关键词分四档短路；抽取与封存细节待看 |
| 7 | 上下文工程（压缩/预算/溢出恢复） | `services/context_compression.py`、chat_agent 中的 prompt 组装 | ✅ | 持久转录 ≠ 活跃上下文：完整结果留在 state/ChatSession，prompt 只放"投影视图"；每步按预算从新到旧保留观察，省略时留恢复提示 |
| 8 | RAG 管线（切块/向量/混合检索/重排/回答门禁） | `services/rag/*.py` | 🟡 | 检索结果先过 answer_gate（证据不足/冲突/歧义就拒答），再交给模型 |
| 9 | Skills（按需加载的领域知识） | `services/skills/registry.py`、`app/skills/*/SKILL.md` | 🟡 | SKILL.md 带 frontmatter 声明触发词/工具/安全级别；激活后把完整指令注入 prompt |
| 10 | 安全边界（ActionDraft / 人工确认 / 权限） | `services/permissions.py`、`api/routes/action_drafts.py` | ⬜ | |
| 11 | 数据模型与持久化 | `db/models.py`（33 张表）、`db/session.py` | ⬜ | |
| 12 | GitHub 集成与同步 | `services/github/*`、`services/scheduler.py` | ⬜ | |
| 13 | 评测（RAGAS / 工具调用准确率） | `services/evals/*`、`api/routes/evaluations.py` | ⬜ | |
| 14 | 代码图谱与本地工作区 | `services/code_search.py`、`knowledge_graph.py`、`project_indexing.py` | ⬜ | |
| 15 | 前端（Next.js + SSE 流式） | `frontend/app/*`、`lib/api.ts` | ⬜ | |
| 16 | 部署与基础设施 | `docker-compose.yml`、`.env.example`、`core/config.py` | 🟡 | Postgres+pgvector、Milvus(+etcd+MinIO)；Redis 可选；配置全部走 pydantic Settings |

### 1.2 下一步学习计划（按优先级）

1. **[ ] 读完 ChatAgent 剩余部分**：`_complete_tool_call` / `_invoke_tool_with_recovery`（工具执行的恢复逻辑）、`_classify_tool_error`（错误分类与重试判定）。
2. **[ ] 把项目跑起来**（`docker compose up` → 配 `.env` → `uvicorn`），在 `/chat` 页面发一条消息，对照 SSE 事件看一次完整的 agent loop。
3. **[ ] 记忆系统**：读 `SessionSealer.seal`、`capture_memory_candidates`、`MemoryTools`；画一张「一条消息从产生 → 被抽取 → 被封存 → 被检索」的生命周期图。
4. **[x] 上下文工程**：弄清 token 预算的五段比例是怎么分配和裁剪的。（✅ 2026-11-27，见 §3.8）
5. **[ ] 安全边界**：追一条「用户要求关闭 Issue」的请求，看它是如何变成 ActionDraft 而不是直接执行的；确认后的写入由谁执行。
6. **[ ] Compact Boundary**：找到 `compact_boundary` 消息的具体格式，确认 Q8。
7. **[ ] 动手实验**：写一个最小的 tool-calling agent（纯 LangGraph，不带 RAG/记忆），对比理解 DevFlow 多了哪些工程化东西。

---

## 2. 项目全景图

### 2.1 一句话定位

DevFlow AI 是一个**面向 GitHub 仓库的工程助手**：用户用自然语言提问，系统通过多个 Agent 协作分析 Issue / PR / CI / 代码 / 文档，给出带证据的结论；所有对外写操作只生成草稿，等人工确认。

### 2.2 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Next.js (App Router) + React + Tailwind，SSE 消费流式事件 |
| 后端 | Python FastAPI，`langchain-openai` + `langgraph` 做 agent 循环 |
| 模型 | DeepSeek（OpenAI 兼容接口），本地 Qwen3-Embedding-0.6B（1024 维） |
| 数据 | PostgreSQL 16 + pgvector（结构化数据）；Milvus 2.5（向量库，依赖 etcd + MinIO） |
| 记忆 | 自建 memory MCP server（stdio JSON-RPC），Agent 通过 MCP 工具读记忆 |
| 评测 | RAGAS（context precision/recall、faithfulness、answer relevancy、tool call accuracy） |

### 2.3 请求主链路（用户发一条消息发生了什么）

```
前端 POST /api/chat/stream
  └─ api/routes/chat.py  _conversation_sse
       ├─ ProgressiveContextManager.ensure_headroom   ← 必要时先压缩历史，腾出空间
       ├─ MessageStore.append (user)                   ← 先落库用户消息
       ├─ EvidenceStore.rebuild_repo                   ← 重建本会话可用的证据索引
       ├─ ContextAssembler.assemble                    ← 组装 system_context / history / evidence
       ├─ _build_conversation_tools                    ← 注册 14 个工具闭包
       └─ ChatAgent.run_stream                         ← 进入 agent loop
            ├─ _activate_skills                        ← 按消息匹配 Skill，注入指令
            ├─ LangGraph: model_decision ⇄ tool_action  ← 原生工具调用循环（max 12 步）
            │     ├─ 记忆工具 → MCP 子进程 → MemoryTools
            │     ├─ 工作区工具 → 读本地 checkout 的文件
            │     ├─ RAG 工具 → Milvus + BM25 混合检索 → rerank → answer_gate
            │     ├─ 专项 Agent → LLM 结构化输出
            │     └─ workflow.run_engineering_review → WorkflowOrchestrator
            └─ 产出 final 事件
       ├─ 落库 assistant 消息 + AgentRun
       └─ SessionSealer.seal                           ← 会话封存，供后续跨会话回忆
```

### 2.4 Agent 家族

| Agent | 职责 | 输出 |
|---|---|---|
| `ChatAgent` | 对话总控，唯一和用户直接交互的 agent；用工具调用驱动一切 | 自然语言回答 + tool_calls + citations |
| `IssueAgent` | 分析 Issue：进入开发 / 等待澄清 / 关闭 / 拆分 / 合并 | `IssueAnalysisOutput` JSON |
| `PRReviewAgent` | 审查 PR：计划 → 执行 → P1/P2/P3 分级 → 合并建议 | `PRReviewOutput` JSON |
| `CIDebugAgent` | 排障 CI：first_error → root_cause → fix_steps | `CIDebugOutput` JSON |
| `ReportAgent` | 生成周报 | Markdown |
| `SafetyAgent` | 判断一个操作是否需要人工确认 | `SafetyOutput` JSON |
| `PlannerAgent` | 把跨领域问题拆成 `WorkflowSpec`（任务 DAG + 验收标准） | `WorkflowSpec` |
| `ObserverAgent` | 检查任务输出：合并门禁、冲突、低置信度、证据缺口 | `WorkflowObservation` |
| `SynthesisAgent` | 汇总所有任务结果成一份决策备忘录 | 文本 |
| `WorkflowOrchestrator` | 串起 Planner → 执行 → Observer → (重规划) → Synthesis | `WorkflowReport` |
| `GitHubRetrievalAgent` / `RecommendationAgent` | 拉取 GitHub 数据 / 推荐负责人 | — |

所有 Agent 继承 `BaseAgent`（只有 `name / description / available_tools` + 抽象 `run(input, context) -> dict`），接口极薄，这是能随意编排的前提。

---

## 3. 模块理解

### 3.1 ChatAgent：原生工具调用循环

**核心结构**（`chat_agent.py` L394–L570）：

```
START → model_decision ──(有 tool_calls)──→ tool_action ──(还有 pending)──→ tool_action
              │                                   │
           (无 tool_calls)                    (pending 清空)
              ↓                                   ↓
             END                    step >= max_steps ? → max_steps_stop → END
                                            否则 → model_decision
```

**关键设计点：**

- **状态是一个 `TypedDict`**（`ConversationState`），LangGraph 节点返回"要更新的 key"，图负责合并。`stream_events` 是个特殊 key，用于把 SSE 事件透传出去，不进状态。
- **系统提示词是稳定前缀**（`_tool_calling_system_prompt`），注释明说"会被缓存"；所有动态内容都在 user prompt 里（`_tool_calling_user_prompt`）。配合 `prompt_cache_key` 做 prefix cache。
- **用户 prompt 是一个"大杂烩"**：上下文使用规则 → 硬性规则 → 工具列表 → 已注册 Skill → 激活的 Skill 全文 → 团队上下文 → 服务端上下文 → 历史覆盖度 → 最近消息 → 已有观察 → 工具索引 → 用户消息。顺序固定，便于调试。
- **防护机制**：
  - `max_steps = 12`：步数预算，超了走 `max_steps_stop`，但仍基于已有证据给结论（状态 `budget_exhausted`）。
  - `max_repeated_tool_calls = 2`：同一工具+同一参数（fingerprint）连续超过 2 次就停，防止模型原地打转（`tool_loop_guard`）。
  - 上下文溢出（`is_context_overflow_error`）→ 自动用 `aggressive=True` 重新投影一次再重试，只重试一次。
- **每步都记录诊断**：`prompt_diagnostics`（估算 token）、`model_usage`（真实用量）、`agent_events`（thought / tool_use / tool_result / action / observation）。这些最终落到 `ChatMessage.meta` 和 `AgentRun`，可回放。

**我的理解：**
这是最标准的 ReAct 模式工程化版本。它的价值不在"图"本身（图很简单），而在**循环终止条件的设计**和**每一步的可观测性**。自己做 agent 时最容易忽略的就是：没有步数预算、没有重复检测、没有用量记录，结果模型一跑偏就无限烧钱。

### 3.2 工具层：注册与实现

`chat.py` 的 `_build_conversation_tools(repo, conversation, db)` 返回一个 `dict[str, ConversationTool]`，14 个工具分四类：

| 类别 | 工具 | 数据来源 | 职责 |
|---|---|---|---|
| 记忆（MCP） | `devflow_search_evidence` / `devflow_get_thread_context` / `devflow_read_session_events` | Postgres（通过 MCP 子进程） | 跨会话回忆、逐字核实、封存会话 |
| 工作区 | `workspace.list_files` / `read_file` / `search_code` | 本地 checkout 目录 | 看当前代码，有路径穿越防护 |
| 知识（RAG） | `rag.search_similar_documents` / `repo_health.generate_summary` | Milvus + Postgres | 非结构化证据检索 |
| 专项/编排 | `issue_agent.*` / `pr_review_agent.*` / `ci_debug_agent.*` / `report_agent.*` / `safety_agent.*` / `workflow.run_engineering_review` | LLM | 领域分析 |

**设计要点：**

- 工具是**闭包**，天然绑定 `repo / conversation / db`，模型只需要给业务参数。`ChatAgent` 用 `_build_langchain_tools` 把它们包成 `StructuredTool`，`GenericToolArgs` 用 `extra="allow"` 兜住各种参数。
- 工具名有**安全名 ↔ 公开名**映射（`_safe_tool_name` / `_public_tool_name`），因为部分模型对 `.` 不友好。
- **工具职责边界写进了 prompt**："当前代码用工作区工具；历史/证据用 RAG；当前会话原话用 thread_context；封存会话用 session_events"。这是防止模型乱选工具的关键。
- **混合 RAG 约定**：服务端在调工具前已经做了一次检索（`[Related Evidence]`），模型只在"不足 / 冲突 / 多子问题"时才主动补查。省掉一轮工具调用。

### 3.3 专项 Agent 与 Prompt 工程

`llm/prompts.py` 的结构：一个 `AI_META_RULES_PROMPT` 被 f-string 拼进每个专项 prompt。元规则五条：

1. 先结论再 WHY，结论能回到证据
2. 不确定就暴露不确定，降 confidence
3. 禁止"looks good"式表演性同意
4. 交接保留 What / Why / Tradeoff / Open Questions / Next Action
5. 外部写入只能出草稿

每个专项 prompt 要求**严格返回符合 XxxOutput 结构的 JSON**，不许 Markdown、不许代码块包裹。对应 schema 在 `schemas/*.py`（Pydantic），配合 `structured_outputs.py` 做校验。

PR 审查的分级规则写得很具体（P1 必阻塞、P2 必阻塞、P3 可不阻塞；有 P1/P2 时 `merge_recommendation` 不能是"建议合入"），这是把**领域知识硬编码进 prompt 约束**，比让模型自由发挥靠谱。

### 3.4 多 Agent 工作流：Planner → Orchestrator → Observer → Synthesis

`workflow_orchestrator.py` 的 `run_spec` 主循环：

```
for attempt in 0..max_replans:          # 默认最多 1 次，上限 2
    round_results = _run_task_graph(spec)   # 执行 DAG
    observation  = ObserverAgent(...)       # 审视结果
    if 不需要重规划: break
    spec = PlannerAgent.replan(...)         # 修计划
synthesis = SynthesisAgent(...)
return WorkflowReport
```

`_run_task_graph` 是一个**按依赖拓扑分批并行**的调度器：

- `ready` = 所有依赖都在 `completed` 里的任务；取前 `max_parallel_tasks` 个用 `asyncio.gather` 并行跑。
- 依赖了失败任务的任务直接标 `skipped`（`dependency_failed`），不执行。
- `ready` 为空但还有 pending → 依赖有环或缺失，全部标 error。
- 单任务有超时（默认 90s，`asyncio.wait_for`），异常兜底为 `error` 结果而不是炸掉整轮。

`_replan_reason` 列出了哪些 Observer 发现可以触发重规划：`task_error / task_skipped / evidence_gap / low_confidence / missing_safety_review / ...`。

**我的理解：**
这是"Plan-and-Execute + 反思"模式，但加了**重规划预算上限**和**图不变检测**（`_same_task_graph`：重规划后任务图没变就不再循环）。重规划最怕的就是无限反思，这里用 `max_replans ≤ 2` + 图签名比对双保险。

### 3.5 RAG 管线与回答门禁

`services/rag/` 目录按职责切分：`document_extraction → document_processing → chunking → embeddings → indexing → vector_store(Milvus) → retrieval → rerank → qa → answer_gate → source_policy`。

`retrieval.py` 里的混合检索权重（L19–L25）：向量 0.62 / 关键词(BM25) 0.30 / 双路召回加成 0.08，每个父文档最多 2 个 chunk，Jaccard > 0.9 视为近重复。中文 token 用单字 + bigram。

`answer_gate.py` 是我觉得最值得学的一块——**在把证据交给模型之前先判断"能不能答"**：

| 判定 | 条件 | 结果 |
|---|---|---|
| `insufficient_evidence` | 没证据 / 最高分低于阈值 / 查询里的强信号（类名、`#123`、错误名）一个都没出现在证据里 | 拒答，提示补充资料 |
| `conflict` | 高分证据中出现极性相反的结论（允许 vs 禁止、成功 vs 失败、必须 vs 可选） | 拒答，提示核对来源 |
| `ask_clarification` | 问题含"这个/那个/它"等指代且证据来自多个来源 | 反问，要具体对象 |
| `answer` | 以上都通过 | 正常生成 |

**我的理解：**
大部分 RAG 教程只讲"检索→生成"，漏了**检索结果质量门禁**。这个 gate 用纯规则（无 LLM）做，成本为零但能挡掉大量幻觉。做自己的 RAG 项目时这是第一个应该抄的东西。

### 3.6 Skills：按需加载的领域知识

`app/skills/<name>/SKILL.md` 结构（以 `pr-review` 为例）：

```yaml
name / title / version / description
entrypoint: pr_review_agent.analyze_pr   # 绑定到哪个工具
tools: [...]                              # 这个 skill 允许用哪些工具
triggers: [pr, pull request, 合并请求, 能不能合并, ...]   # 关键词触发
workflow_steps: [...]                     # 写进 prompt 的步骤列表
output_contract: PRReviewOutput
safety_level: read_only
```

正文是完整指令，`references/` 下放按需读取的检查清单。

`SkillRegistry` 启动时加载所有 SKILL.md，校验 name/entrypoint 唯一。`ChatAgent._activate_skills` 按消息匹配 triggers，激活后：

- prompt 里注入**完整指令 + 资源内容**（`SkillActivation.prompt_block`）
- 工具描述追加 skill 后缀（`tool_description_suffix`）
- `_explicit_skill_tool_violation` 检查模型是否调用了 skill 不允许的工具
- `_record_skill_validation` 记录这次 skill 执行的校验结果（步骤是否都做了）

**我的理解：**
这是"渐进式披露"（progressive disclosure）的落地：skill 列表永远在 prompt 里（很短），完整指令只在激活时才进 prompt。和 Anthropic 的 Agent Skills 设计思路一致。关键在于 **trigger 是关键词匹配而不是 LLM 判断**——便宜、可预测、可测试。

### 3.7 记忆系统（初识，待深入）

目前只知道结构：

- `ChatMessage` / `ChatSession`：原始消息与会话片段
- `ThreadMemory` / `ConversationMemory`：线程级和会话级记忆（facts / tasks / user_preferences / repo_context / citations）
- `EvidenceItem` / `RecallEvent` / `MemoryCandidate`：证据索引、召回事件、候选记忆
- `SessionSealer.seal`：每轮对话结束后封存会话
- `MemoryTools`（`services/chat_memory.py`）：三个 MCP 工具的实际实现
- `mcp/memory_server.py`：一个 stdio JSON-RPC 的 MCP server，`call_memory_mcp` 从主进程拉起子进程调用

待弄清：记忆是怎么从对话中**抽取**出来的？`MemoryCandidate` 怎么变成正式记忆？压缩边界（Compact Boundary）前后怎么保证不丢信息？

### 3.8 上下文工程（已理解核心机制）

**核心思想：持久转录 ≠ 活跃上下文。** `_runtime_tool_context` 的 docstring 明说这是学 Claude Code 的做法——完整的 observations / events 永远留在 `state` 里并封存进 `ChatSession`，只有一份"投影后的视图"进 prompt。

**三层机制：**

1. **请求前腾空间**：`ProgressiveContextManager.ensure_headroom` 在每轮请求开始前检查压力，必要时压缩历史。
2. **每步投影工具结果**（`_runtime_tool_context`，L1474–L1582）：
   - 工具观察总预算 = `tool_observation_tokens`（aggressive 时取 1/4，最低 512）
   - 单条预算 = clamp(预算 / 条数, 160, 1400)；**从最新的往前保留**，装不下的旧观察直接省略
   - 每条只留 `answer_preview`（裁剪后的摘要），丢掉完整 `answer` / `content`
   - 被省略时在开头插一条 `{"compacted": true, "omitted_old_observations": N, "recovery": "完整结果在 ChatSession transcript"}` 告诉模型去哪找回
   - 工具事件索引只保留 type/step/tool_name/arguments/status/error_kind 等元数据，参数超 240 token 就裁
3. **溢出时反应式压缩**：模型报 context overflow → 用 `aggressive=True` 重新投影（服务端上下文和最近历史也同时裁）再重试一次。

**预算参数**（`config.py`）：

```
context_max_input_tokens = 24000          # 输入总预算
context_reserved_response_tokens = 3000
五段比例：system 0.12 / memory 0.22 / evidence 0.34 / recent 0.22 / tool 0.10
压力阶段：normal → warning(20k buffer) → auto_compact(13k) → aggressive(8k) → manual_path(3k)
microcompact 保留最近 8 条；compact 保留最近 8 条，摘要 1800 token
模型窗口表：MODEL_CONTEXT_WINDOWS / MODEL_OUTPUT_WINDOWS 按模型名查（deepseek-v4-pro 1M / 384k）
```

**我的理解：**
这是整个项目最"Claude Code 味"的部分。关键洞察是：**模型不需要看到完整的工具返回，只需要看到足够做下一步决策的摘要，并且知道完整版在哪**。这样既省 token 又不丢可追溯性。`COMPACTABLE_TOOL_HINTS` 里把 `read / grep / shell / web_fetch` 也列进去了——说明作者把"可再生成的工具结果"视为可以安全清理的一类。

**记忆预取策略**（`_memory_context_policy`，L1090–L1160）：按关键词分四档——
- 显式提到工具名 / "历史证据" / "封存会话" → 强制调对应工具
- "刚刚说 / 上一条消息" → `immediate_recall`；"之前说过 / 你记得" → `broad_recall`
- 含"原话 / 逐字 / 审计" → 强制 `devflow_get_thread_context` 逐字核实
- 最近窗口能回答 → `direct_recent_history`，**不调工具**，省钱

这解答了我的 Q6：预取不是和"模型自主"矛盾，而是**用规则把明显不需要工具的情况短路掉**，模型只在模糊地带才自主决策。

### 3.9 安全边界（待深入）

已知：

- Prompt 层：元规则第 5 条 + system prompt "写入必须先调安全工具，只返回草稿"
- `SafetyAgent.classify_action_risk` 工具：对 comment / 创建 Issue / 改 label / 关闭 Issue / 发报告 五类操作强制 `requires_confirmation=true`
- `ActionDraft` 表 + `/api/action-drafts` 路由 + 前端 `action-drafts` 页面：草稿的 CRUD 与确认
- `permissions.py`：权限服务
- `AuditLog` 表：审计

待弄清：确认后是**谁**执行写入？有没有二次校验？token 怎么存（`token_encryption_key` / `github_token_encrypted` 字段说明是加密存的）？

### 3.10 数据模型（33 张表，按域分组）

| 域 | 表 |
|---|---|
| 账号与仓库 | `User` `Repository` `Workspace` `ProjectIndexState` |
| 对话 | `Conversation` `ChatMessage` `ChatSession` `ThreadMemory` `ConversationMemory` `EvidenceItem` `RecallEvent` `MemoryCandidate` `ChatFeedback` |
| GitHub 对象 | `Issue` `PullRequest` `PRFile` `PRReviewComment` `WorkflowRun` `SvnRevision` |
| 知识 | `Document` `KnowledgeBaseConfig` `KnowledgeSourceDocument` `RetrievalTestRun` `CodeSymbol` `CodeRelation` `KnowledgeGraphEdge` |
| Agent 运行 | `AnalysisResult` `AgentRun` `AgentWorkflowRun` `AgentTaskRun` `EvalRun` |
| 安全 | `ActionDraft` `AuditLog` |

值得注意：向量不在 Postgres（`main.py` 启动时把 `documents.embedding` 列删了），全部在 Milvus；Postgres 只存元数据和全文。

### 3.11 前端与流式

`frontend/app/chat/page.tsx` 很薄：`apiPostStream` 用 `fetch` + `getReader()` 读 SSE，按 `event` 名分发——`delta` 追加文本，`final` 直接 `JSON.stringify` 展示。说明前端目前是**调试面板级别**，真正的交互逻辑都在后端事件里。`workflow-runs` 页面消费 `agent_events` 展示多 Agent 过程。

### 3.12 基础设施

`docker-compose.yml`：`postgres(pgvector)` 必选；`etcd + minio + milvus` 一组；`redis` 在 `optional` profile 里。`main.py` 启动时 `create_all` + 手写 `ALTER TABLE` 补列（注释说是课程项目做法，生产要用 Alembic），并起 `periodic_repo_sync_loop`（每 300s 同步仓库）。

---

## 4. 可迁移的设计模式（从 DevFlow 学到的）

> 这一节是"剥离 DevFlow 业务之后仍然成立"的东西，自己做项目时直接对照。

| # | 模式 | DevFlow 中的体现 | 为什么重要 |
|---|---|---|---|
| P1 | **薄 Agent 接口** | `BaseAgent` 只有 `run(input, context) -> dict` | 编排器不需要知道每个 Agent 的细节，随便组合 |
| P2 | **原生工具调用而非解析文本** | `ChatOpenAI` + `StructuredTool`，`tool_calls` 是结构化的 | 不用正则解析 "Action: xxx"，错误率低一个量级 |
| P3 | **稳定系统前缀 + 动态用户提示** | system prompt 注释"会被缓存"，所有动态内容在 user prompt | 省 70%+ 的 prompt 费用（prefix cache） |
| P4 | **循环必须有预算和刹车** | `max_steps` / `max_repeated_tool_calls` / `max_replans` / 单任务 timeout | 没有刹车的 agent 迟早烧爆预算 |
| P5 | **重规划要有上限 + 变化检测** | `max_replans ≤ 2` + `_same_task_graph` | 防止"反思→重规划→没变→再反思"的死循环 |
| P6 | **依赖失败要显式传播** | `dependency_failed` → skipped，不执行下游 | 下游任务拿到空输入会产出垃圾结论 |
| P7 | **检索结果先过门禁再生成** | `answer_gate`：证据不足/冲突/歧义就拒答 | 零成本挡幻觉 |
| P8 | **渐进式披露的领域知识** | Skill 列表常驻 prompt，全文按需加载 | prompt 不会被几十个领域指令撑爆 |
| P9 | **写操作只出草稿** | `SafetyAgent` + `ActionDraft` + 人工确认 | Agent 永远不该有未经确认的破坏性权限 |
| P10 | **每步可观测** | `agent_events` / `model_usage` / `prompt_diagnostics` 落库 | 没有记录就没法 debug 和评测 |
| P11 | **把领域规则硬编码进 prompt 约束** | PR P1/P2 必阻塞；merge_recommendation 枚举 | 比让模型"自己判断"稳定得多 |
| P12 | **用规则替代 LLM 做廉价判断** | Skill 触发用关键词；answer_gate 纯规则；重复检测用指纹 | 能不用模型的地方就不用，省钱且可测试 |
| P13 | **工具职责边界写进 prompt** | "代码用工作区、历史用 RAG、原话用 thread_context" | 工具多了模型会乱选，必须明确分工 |
| P14 | **结构化输出用 Pydantic 双向约束** | prompt 里说"符合 XxxOutput 结构"，代码里 `model_validate` | prompt 和 schema 对齐，解析失败能兜底 |

---

## 5. 动手做项目的参考清单

> 如果我自己做一个 agent 应用，从 DevFlow 可以直接借用的架构骨架和顺序。

### 5.1 最小可用骨架（MVP）

```
1. BaseAgent（薄接口）+ 一个 ChatAgent（LangGraph 3 节点循环）
2. 工具注册：dict[str, async callable]，闭包绑定上下文
3. 三个基础工具：读文件 / 搜索 / 一个业务工具
4. 循环刹车：max_steps + 重复检测
5. 事件流：thought / tool_use / tool_result / final → SSE
6. 落库：每次 run 存 messages + tool_calls + usage
```

### 5.2 进阶顺序（DevFlow 的演进路径推测）

```
MVP → 加专项 Agent（结构化输出）→ 加 RAG（先 answer_gate 再接向量库）
    → 加记忆（短期先做，长期后做）→ 加 Skills（领域多了再加）
    → 加多 Agent 工作流（单 agent 搞不定跨域问题时再加）
    → 加评测（RAGAS + 工具调用准确率）
    → 加安全层（有写操作需求时立即加）
```

### 5.3 技术选型对照

| 需求 | DevFlow 选择 | 替代方案 | 我的倾向（待验证） |
|---|---|---|---|
| Agent 框架 | LangGraph | 手写循环 / OpenAI SDK 原生 / CrewAI / AutoGen | |
| 向量库 | Milvus（重） | pgvector / Qdrant / Chroma / sqlite-vec | 小项目直接 pgvector，少一个组件 |
| 结构化输出 | Pydantic + prompt 约束 | OpenAI `response_format` / `with_structured_output` | |
| 记忆 | 自建表 + MCP | mem0 / Letta / Zep | |
| Embedding | 本地 Qwen3-0.6B | bge-m3 / OpenAI / 通义 API | |
| 评测 | RAGAS | DeepEval / promptfoo / 自建 | |
| 流式 | SSE | WebSocket | SSE 够用且简单 |

### 5.4 我想动手验证的实验

- [ ] **E1**：用 LangGraph 手写 3 节点循环，故意去掉 `max_repeated_tool_calls`，看模型会不会原地打转。
- [ ] **E2**：把 `answer_gate` 的逻辑抄到一个纯 pgvector 项目里，测拒答率对幻觉的影响。
- [ ] **E3**：对比 system prefix 固定 vs 不固定时的 prompt cache 命中率（看 `model_usage` 里的 cached tokens）。
- [ ] **E4**：写一个最小 Skill 注册器，验证"关键词触发 + 按需注入"在 prompt 长度上的节省。
- [ ] **E5**：在 DevFlow 里追一条完整请求的 `agent_events`，画时序图。

---

## 6. 问题与困惑清单

> 状态：❓未解决 ｜ 🔍正在查 ｜ ✅已解决（写结论）

### 关于架构

- ❓ **Q1** 为什么记忆工具要走 MCP 子进程而不是直接函数调用？是为了进程隔离、复用其他 MCP 客户端，还是纯粹为了练习 MCP 协议？性能开销（每次拉起子进程？）怎么控制？
- ❓ **Q2** `WorkflowOrchestrator` 自己也继承 `BaseAgent`，并被注册为 `workflow.run_engineering_review` 工具——这种"编排器也是一种工具"的设计，嵌套调用时 context 和 budget 怎么传递？
- ❓ **Q3** `main.py` 用 `create_all` + 手写 `ALTER TABLE` 而不是 Alembic，注释说是课程项目做法。生产环境这种 schema 演进方式的风险有多大？

### 关于 ChatAgent

- ✅ **Q4** `_tool_calling_user_prompt` 每一步都重新拼完整 prompt（包括历史、观察、工具列表），那 LangGraph 的 message history 实际上没有用于模型调用？模型每步看到的都是"投影后"的上下文而不是真实对话？
  → **结论：对。** 每步只发 `[SystemMessage, HumanMessage]` 两条，没有把 LangGraph 的消息历史喂给模型。模型看到的"历史"是 `_runtime_tool_context` 投影后的 `prompt_observations` + 裁剪过的工具事件索引。完整 observations 留在 state 里用于封存。这是刻意的"durable transcript vs active context"分离（docstring 明说参考 Claude Code）。
- ❓ **Q5** `max_repeated_tool_calls = 2` 的 fingerprint 是"工具名 + 参数 JSON"，但有些场景 legitimately 需要轮询（比如等 CI 跑完）。这个阈值会不会误伤？DevFlow 有轮询类工具吗？
- ✅ **Q6** `_prefetch_memory_context` / `_prefetch_project_context` 会在模型决策**之前**预取一些上下文，这和"让模型自己决定调工具"的理念是不是有点矛盾？
  → **结论：不矛盾，是刻意的短路设计。** `_memory_context_policy` 用关键词把情况分成四类：显式要求工具 / 跨会话 / 逐字核实 → 强制调工具；"刚刚说"类且最近窗口能回答 → `direct_recent_history` 直接不调工具。只有模糊地带才交给模型自主决策。这是用廉价规则减少模型决策点。
- ❓ **Q7** `ThreadMemory` 和 `ConversationMemory` 的边界是什么？一个 Conversation 包含多个 Session（封存片段），那 Thread 又是什么粒度？
- 🔍 **Q8** "Compact Boundary"（压缩边界）前后，模型怎么知道"之前的原话被压缩了、需要去 `devflow_read_session_events` 查原文"？
  → 已知线索：`context_compression.py` 有 `COMPACT_BOUNDARY_SUBTYPE = "compact_boundary"` 和 `MICROCOMPACT_MARKER`；`chat_memory.py` 有 `is_compact_boundary_message` / `messages_after_compact_boundary`。prompt 里也有"内容被截断或压缩时才调记忆工具"的规则。**待确认**：边界消息具体长什么样、是否带恢复指引。

### 关于记忆与上下文

- ❓ **Q7** `ThreadMemory` 和 `ConversationMemory` 的边界是什么？一个 Conversation 包含多个 Session（封存片段），那 Thread 又是什么粒度？
- ❓ **Q8** "Compact Boundary"（压缩边界）前后，模型怎么知道"之前的原话被压缩了、需要去 `devflow_read_session_events` 查原文"？是靠 prompt 里的标记吗？
- ❓ **Q9** 五段预算比例（0.12/0.22/0.34/0.22/0.10）是怎么调出来的？有没有实验依据？evidence 占 34% 是因为 RAG 是核心？

### 关于 RAG

- ❓ **Q10** 向量 0.62 / 关键词 0.30 / 双路 0.08 这组权重是怎么定的？有没有在 `RetrievalTestRun` 里做网格搜索？
- ❓ **Q11** `answer_gate` 的 `_detect_conflict` 用的是极性词硬匹配（允许/禁止、成功/失败），误判率如何？比如"不允许在测试中跳过"和"允许跳过"会被判冲突吗？
- ❓ **Q12** Postgres 的 `documents.embedding` 列被删掉、向量全放 Milvus——但 `cosine_similarity` 函数还留在 `retrieval.py` 里，是还有地方在用（比如本地 fallback）吗？

### 关于安全

- ❓ **Q13** 用户在 `action-drafts` 页面确认草稿后，是谁、在哪个进程里执行 GitHub 写入？有没有幂等/防重放？
- ❓ **Q14** `demo_mode: True` 默认开启——这个模式下安全策略有什么不同？会不会绕过人工确认？

### 关于评测

- ❓ **Q15** `ragas_agent_goal_accuracy` / `ragas_tool_call_accuracy` 是怎么定义 ground truth 的？需要预先标注"正确工具序列"吗？
- ❓ **Q16** `EvalRun` 和 `AgentRun` 的关系——评测是离线跑测试集，还是在线抽样真实对话？

---

## 7. 学习日志

> 每次学习后追加一条：日期 / 看了什么 / 新的理解 / 下一步。

### 2026-11-27 · 建立全景

**看了**：`docs/architecture/*`、`main.py`、`workflow_orchestrator.py`、`chat_agent.py`（L1–220、L394–653、L950–1029）、`chat.py`（工具注册与 SSE 主流程）、`prompts.py`、`answer_gate.py`、`skills/registry.py`、`pr-review/SKILL.md`、`memory_server.py`（前 140 行）、`config.py`、`docker-compose.yml`、前端 chat 页。

**新理解**：
- DevFlow 的核心不是"很多 Agent"，而是**一个会用工具的 ChatAgent + 一组可以被当作工具的专项 Agent**。多 Agent 编排（`workflow.run_engineering_review`）本身也只是一个工具。
- 工程化的重点在三处：**循环刹车**（步数/重复/超时/重规划上限）、**上下文投影**（每步重新拼 prompt 并按预算裁剪）、**回答门禁**（检索结果先过规则再给模型）。
- Skill 的 trigger 是关键词匹配，不是 LLM 判断——这是刻意的"廉价可预测"选择。

**下一步**：读 `_complete_tool_call` / `_invoke_tool_with_recovery`（工具执行的恢复逻辑）；把项目跑起来看一次真实事件流；开始记忆系统的抽取与封存部分（`SessionSealer`、`capture_memory_candidates`）。

### 2026-11-27 · 补：上下文投影机制

**看了**：`chat_agent.py` `_runtime_tool_context`（L1474–L1582）、`_memory_context_policy`（L1090–L1160）、`context_compression.py` 头部常量。

**新理解**：
- LangGraph 在这里只是个**循环控制器**，不是对话记忆载体——每步模型只收到 system + 一条动态 user prompt，历史完全由自己投影。
- 工具结果投影策略：**从新到旧**保留，单条按预算均分（160–1400 token），只留 `answer_preview`，省略的留"去 ChatSession 找回"的提示。
- 记忆预取是**关键词规则短路**，不是 LLM 判断；目的是减少模型决策点，不是替代模型。
- `COMPACTABLE_TOOL_HINTS` 把 read/grep/shell/web_fetch 视为"可再生成"的工具结果，可以安全清理。

**解决了**：Q4、Q6（见困惑清单）。**推进了**：Q8（找到线索，待看边界消息的具体格式）。

**下一步**：同上。

---

## 附：文件索引（按学习顺序）

| 顺序 | 文件 | 行数 | 说明 |
|---|---|---|---|
| 1 | `backend/app/main.py` | 169 | 入口，路由注册，启动时建表与迁移 |
| 2 | `backend/app/api/routes/chat.py` | 1828 | 最核心的路由文件：工具注册、SSE、工作流持久化 |
| 3 | `backend/app/services/agents/chat_agent.py` | 2066 | ChatAgent 全部逻辑 |
| 4 | `backend/app/services/agents/workflow_orchestrator.py` | 483 | 多 Agent 编排 |
| 5 | `backend/app/services/agents/base.py` | 22 | Agent 接口 |
| 6 | `backend/app/services/llm/prompts.py` | 118 | 所有专项 prompt |
| 7 | `backend/app/services/rag/answer_gate.py` | 131 | 回答门禁 |
| 8 | `backend/app/services/rag/retrieval.py` | 685 | 混合检索 |
| 9 | `backend/app/services/skills/registry.py` | 380 | Skill 注册 |
| 10 | `backend/app/mcp/memory_server.py` | 245 | 记忆 MCP server |
| 11 | `backend/app/services/chat_memory.py` | — | 记忆工具实现 |
| 12 | `backend/app/services/context_compression.py` | — | 上下文预算与压缩 |
| 13 | `backend/app/db/models.py` | — | 33 张表 |
| 14 | `backend/app/core/config.py` | 93 | 所有可调参数 |
| 15 | `frontend/lib/api.ts` + `app/chat/page.tsx` | — | SSE 消费 |
