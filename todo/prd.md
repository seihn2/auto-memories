# 自动化 Galgame 多 Agent 创作管线 PRD（Python，面向 MM 投稿）

## 1. 背景与目标
- 自动化生成 galgame 的剧情、分支、视觉描述与玩法脚本，降低创作成本。
- 强调多 Agent 协同、可控生成、可解释与可复现，适合作为 MM 会议的系统/应用论文。

## 2. 范围与产出
- 剧情大纲与分支图（主线/支线/旗标变量）。
- 场景脚本：旁白、对白、表情/动作、BGM/SE 建议。
- 视觉描述：立绘/CG/镜头/光照/风格标签，可对接文生图。
- 玩法脚本：条件/变量/跳转，导出 JSON/DSL。
- QA 报告（一致性、伦理、安全、风格），用户模拟报告（分支覆盖率、满意度估计）。

## 3. 角色与多 Agent
- Producer Agent：整理主题/风格/伦理边界 → brief。
- Lore/Canon Agent：维护设定库，检索与一致性校验。
- Narrative Planner Agent：章节/节点/分支图设计（含变量/旗标）。
- Scene Writer Agent：逐节点脚本生成，调用设定校验。
- Visual Director Agent：生成视觉描述（角色姿态、镜头、光影、风格）。
- Gameplay Scripter Agent：分支与条件转 DSL/JSON。
- QA/Guardrail Agent：一致性、敏感词/伦理、风格、节奏检查与自动改写。
- User Simulator Agent：基于玩家画像蒙特卡洛游玩，输出覆盖率与体验指标。
- Orchestrator：任务分解、上下文路由、缓存/记忆、工具调用与回退重试。

## 4. 数据与知识
- 设定库：角色卡、世界观词条、地点/道具表（JSON/Markdown + 向量检索）。
- 剧情模板：起承转合、分支模式（好感度门槛、旗标）。
- 约束：伦理/安全词表、风格规范、长度/节奏限制。
- 小样本：高质量场景脚本与分支示例，用于 few-shot/对比评测。

## 5. 核心输出 Schema（摘要）
- StoryBrief：主题、世界观、伦理约束、目标受众、长度。
- CharacterCard：姓名、性格、口癖、背景、禁忌、视觉标签。
- SceneNode：id、章节、前置条件、变量操作、旁白、对白[]（角色/表情/语气）、分支选项。
- BranchOption：文案、条件表达式或 flag、跳转 id。
- VisualCue：立绘/CG 描述、镜头、光影、风格标签。
- QAReport：一致性评分、伦理标记、改写建议。
- NarrativeGraph(JSON)：节点、边、状态变更、终局标识。

## 6. 系统流程
1) 需求输入 → Producer 汇总 brief。  
2) 设定装载 → Lore 建索引 + 规则校验。  
3) 剧情规划 → Planner 产出分支图/变量。  
4) 场景写作 → Writer 生成节点脚本；Visual 生成视觉描述；Gameplay 编译 DSL。  
5) QA/Guardrail → 敏感词/伦理/一致性/风格；必要时自动重写或退回。  
6) 用户模拟 → 玩家画像蒙特卡洛游玩，收集覆盖率与节奏指标。  
7) 汇编导出 → narrative graph + 视觉描述 + QA/模拟报告（版本化记录）。

## 7. 技术栈（Python）
- 框架：Python 3.10+，FastAPI（服务），Pydantic（Schema），LangChain/LLM SDK。
- 编排：自定义 Orchestrator + 任务队列（Celery/RQ + Redis）；或 Ray/Prefect/Temporal。
- 检索：FAISS/Chroma（设定库嵌入）；规则校验（jsonschema/正则）。
- Guardrail：敏感词 + LLM 评审，Guardrails 库可选。
- 评测：LLM self-critique + ROUGE/BERTScore；分支覆盖率/节奏指标。
- 可视化：NetworkX→viz 分支图；Streamlit/Gradio demo。
- 存储：生成链路、提示、模型版本、参数、QA 结果（SQLite/Postgres）。

## 8. 评测设计（面向 MM）
- 定量：一致性评分、分支覆盖率、敏感内容检出率、重写成功率、成本与时延。
- 主观：小样本人工打分；AB（有/无 QA Agent）。
- 消融：无检索、无 QA、无模拟、单 Agent vs 多 Agent。
- 案例：小型 galgame demo（多结局）。

## 9. 风险与缓解
- 伦理合规：敏感词/规则 + LLM 审核双轨；高风险内容拒绝或降级。
- 人设漂移：设定检索 + 角色卡硬约束 + 节点一致性检查。
- 幻觉/冲突：交叉验证、变量约束验证、引用检查。
- 成本/时延：缓存、并行生成、上下文摘要。
- 版权：仅用自建设定与合成示例，避免侵权数据。

## 10. 里程碑
- M0：定 Schema/DSL + 小样本设定/剧本。
- M1：Orchestrator + Planner/Lore/Writer 基线，单线生成。
- M2：QA/Guardrail、分支与变量、JSON 导出、可视化。
- M3：User Simulator + 评测与消融。
- M4：打磨 demo，撰写论文与报告。

## 11. 代码骨架结构（建议）
- `app/main.py`：FastAPI 入口，路由 /generate, /qa, /simulate, /export。
- `agents/`：producer.py, lore.py, planner.py, writer.py, visual.py, gameplay.py, qa.py, user_sim.py, orchestrator.py。
- `schemas/`：brief.py, character.py, scene.py, graph.py, qa.py。
- `services/`：llm.py（模型路由/重试）、retrieval.py、guardrail.py、exporter.py、simulator.py。
- `data/`：设定库与小样本。
- `notebooks/`：实验与评测。

## 12. 简要编排伪代码
```python
class Orchestrator:
    def run(self, brief: StoryBrief):
        canon = LoreAgent().build_canon(brief)
        outline = PlannerAgent().plan(brief, canon)
        scenes = []
        for node in outline.nodes:
            s = SceneWriterAgent().write(node, canon)
            v = VisualAgent().describe(node, s, canon)
            g = GameplayAgent().compile(node, s)
            qa = QAAAgent().review(node, s, v, g, brief, canon)
            scenes.append((s, v, g, qa))
        sim = UserSimAgent().simulate(outline, scenes, brief)
        return Exporter().export(outline, scenes, sim)
```

## 13. 下一步
- 若需落地代码脚手架，可按上述目录初始化，并补全 Pydantic Schema 与函数签名。
- 可先用小型 LLM + 本地向量库完成 M1，再迭代 QA/模拟与可视化。

