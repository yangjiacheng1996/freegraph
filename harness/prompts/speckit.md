# /speckit.constitution
<宪法模板>

# /speckit.specify
<feature提示词>


# 是否进行clarify
我已经更新了spec，本来应该执行/speckit.clarify，针对spec中模棱两可的地方，向我提问，我可以帮你做决策，或者给出我的想法。
但是clarify可能会引入不必要的新问题，导致我无休止的修改spec，所以能不做clarify就尽量不做。
如果你发现spec已完善无需clarify，我就继续plan。

# /speckit.clarify
请针对spec中模棱两可的地方，向我提问，我可以帮你做决策，或者给出我的想法。
注意，向我提问时，问题和选项都必须是中文，因为我读英文比较吃力。

#### clarify 的收窄纪律（**2026-11-12 宪法 v1.9.0 原则 XI** · MUST）
- **先自查**：每个要问的点 MUST 先查上游 ⇒ **上游有答案 ⇒ 照抄 ⇒ 不许问**。
- 只许问**「上游没答案」**的点（即落在**必须自研区**的 4 类里、或上游自身无定论之处）。
- **MUST NOT** 把「可以照抄但抄起来麻烦」的点拿来问 ⇒ 那不是决策点，是执行点。
- 注意有的提问是项目管理方面的，有的问题是代码功能实现方面的。我不关心本项目如何管理，我关心代码功能实现。项目管理问题请你直接按照你的推荐来就可以，不必再问我，但是代码功能实现非常重要，必须提问，甚至我会和你讨论。

#### 是否进行第二次clarify
是否还存在模棱两可的地方？是否需要我再执行一轮 /speckit.clarify ？

#### 第二轮clarify
我觉得spec还是有很多不确定的地方，需要再执行一轮clarify，请向我提问。

#### 注意事项
- 第一次生成spec后，至少人工回答10个选择题，clarify一轮5道题，至少两轮。
- analyse后如果发现spec问题，再次执行/speckit.specify后谨慎使用clarify，能不用就不用，否则clarify会引入新的spec问题再次被analyse检查出来，你永远死循环无法走到implement。
- 每个feature的clarify总轮数不得超过6轮，不超过30个选择题。否则重新设计spec。

# /speckit.plan
我已经更新了spec，请你接着更新plan

# /speckit.checklist
我已经更新了spec和plan，请你更新checklist

# /speckit.tasks
我已经更新了spec和plan，请你更新tasks

# /speckit.analyse 
我更新了 B15F1 的 spec、plan、tasks，请你阅读相关文档，检查三者内容是否有问题，是否对齐。如果遇到难以决策的地方可以question问我，提问时给出推荐选项，语言中文。分析之前，建议先阅读`harness/proposals/立项书.md`。

# analyse之后（有critical）
好的，我看到你发现了一些问题。我授权你可以直接修改所有spec/中的文件，以修复以上问题。修复完成后我会新开会话再次执行/speckit.analyse检查。
如果宪法有问题，请直接修改宪法。
如果你认为这些问题太小，忽略不计，无需修复，也可以建议我直接执行/speckit.implement 。
我不会人工修改文档和代码，因为我担心我的失误导致项目走偏，并且人工修改成本过高，我没有这个时间。

# 直接修复（无critical问题可用）
本次analyse检查没有发现critical问题，所以都是小问题，我授权你可以修改本项目的任何文件，请你直接修改文件，修复上述问题，有难以决策的地方可以询问我。

# constitution问题
我看到了你的回答，明白现在需要更新宪法。请你给出宪法更新的提示词，我会新建另一个会话，开始执行/speckit.constitution +提示词 ，来修改宪法。

# /speckit.implement
根据 harness/docs/ 目录中的 LangChain、LangGraph 官方文档，harness/proposals/立项书.md，以及相关 spec，完成 B15F1 的 TDD 软件开发和测试。

# 询问开发进度
全部开发完成了吗，我可以开始执行acceptance.py一键验证吗？

# /sepckit.converge
我更新了 B<n>F<m> 的代码，请你根据代码改动，反向更新相关的 spec、plan、tasks。


# 收尾
人工验收通过，请你做收尾工作，该勾选的文件就勾掉，该签的就签。
收尾完成后，看看是否需要更新harness/features/后续feature的提示词。
以上两个工作完成后，请你提交和push代码。注意，所有非敏感文件都push，携带敏感数据的文件加入.gitignore，不能push。
push完成后，请你检查 https://github.com/yangjiacheng1996/freegraph/actions 中的门禁是否通过，遇到失败需要修理。如果需要下载pytest Artifact请你告诉我。

# 增补与修改。
本项目v1最终做到哪里算圆满？回答如下：
1. runtime能力是第一目标。80%价值是runtime，那么本项目永远跟踪Langgraph、其他同类图框架的runtime能力，如果本项目完结，但是日后发现了更优秀的runtime设计，应该积极更新本项目。再v1阶段，freegraph就应该对齐上游LangGraph的全部runtime能力，不允许留给后续v2。
2. 图框架的可视化能力，必须做到三点，图可以导出mermaid；运行时事件流数据可导出，加载到第三方平台例如LangFuse；图框架不亲自实现交互式调试IDE，但是必须留下可调用的钩子或者接口或者SDK，让后续开发者基于图框架开发出自己的IDE、RPA工具。
可以看出，图框架的数据可导出，可被调用。做到这些，图框架就算圆满了。

为了达成本项目freegraph的v1.0大圆满，根据COMPAT.md的串行修改顺序，接下来需要修改/补充 Feature B25F1 ，我将使用/speckit.clarify修改spec，需要你提供一段提示词，请你将clarify提示词写入 `harness/features/B25F1_clarify_修改提示词.md`。
并且修改`.specify/feature.json`，将当前spec激活到 B25F1 。
参考资料包括 `harness/reports/图框架的行业定位.md` 。

# 新feature
本项目v1最终做到哪里算圆满？回答如下：
1. runtime能力是第一目标。80%价值是runtime，那么本项目永远跟踪Langgraph、其他同类图框架的runtime能力，如果本项目完结，但是日后发现了更优秀的runtime设计，应该积极更新本项目。再v1阶段，freegraph就应该对齐上游LangGraph的全部runtime能力，不允许留给后续v2。
2. 图框架的可视化能力，必须做到三点，图可以导出mermaid；运行时事件流数据可导出，加载到第三方平台例如LangFuse；图框架不亲自实现交互式调试IDE，但是必须留下可调用的钩子或者接口或者SDK，让后续开发者基于图框架开发出自己的IDE、RPA工具。
可以看出，图框架的数据可导出，可被调用。做到这些，图框架就算圆满了。
为了达成本项目freegraph的v1.0大圆满，根据COMPAT.md的串行修改顺序，接下来需要新增 Feature B34F1, 我将使用/speckit.specify新建spec，需要你提供一段提示词。请你将新提示词写入`harness/features/`目录中，文件名按照规范来命名。
参考资料包括 `harness/reports/图框架的行业定位.md` 。

# 最终
本项目v1最终做到哪里算圆满？回答如下：
1. runtime能力是第一目标。80%价值是runtime，那么本项目永远跟踪Langgraph、其他同类图框架的runtime能力，如果本项目完结，但是日后发现了更优秀的runtime设计，应该积极更新本项目。再v1阶段，freegraph就应该对齐上游LangGraph的全部runtime能力，不允许留给后续v2。
2. 图框架的可视化能力，必须做到三点，图可以导出mermaid；运行时事件流数据可导出，加载到第三方平台例如LangFuse；图框架不亲自实现交互式调试IDE，但是必须留下可调用的钩子或者接口或者SDK，让后续开发者基于图框架开发出自己的IDE、RPA工具。
可以看出，图框架的数据可导出，可被调用。做到这些，图框架就算圆满了。

为了达成本项目freegraph的v1.0大圆满，根据COMPAT.md的串行修改顺序，接下来需要实现 B34F1，这个feature我不需要再使用speckit了。
这一个feature计划完成如下任务：
1. 本项目梳理：更新COMPAT.md内容，梳理本项目与上游LangGraph的字段表。其他内容一并更新。语言精炼一点，不必要的文字直接删除。
2. 可运行示例。在COMPAT.md中需要有“特性表”，列举本项目有哪些特性（开发者使用本项目能做什么？），每一个特性都要在 `harness/demo/` 中有对应的证明脚本。证明脚本最好搭配html，这样方便可视化展示。特性表证明脚本一一对应。
3. 人工手动验收：我会逐个运行特性的证明脚本，人眼观察每个特性的表现，找出问题并修复，直到所有特性功能OK。
4. 开发者文档。图框架一般用于Agent Loop开发、可视化RPA工具开发、可视化工作流IDE开发。所以需要有开发者文档。可以根据特性为单位进行文档撰写。这些开发者文档也提供给AI辅助编程工具（claude code、Codex、OpenCode、Cline等）的阅读。要有OverView.md、QuickStart.md，仿照一般开源项目官方文档格式。
5. 其他补充：更新README。文档化 JSON schema + 示例级图描述交换格式（B6F1 裁定 15 余量归并）
