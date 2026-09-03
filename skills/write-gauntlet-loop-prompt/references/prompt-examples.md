# Gauntlet Loop Prompt 参考案例

这些案例用于学习“目标 → 固定标杆合同 → 简短循环提示词”的转换方式。不要把案例当成固定模板，也不要复制与当前任务无关的实现细节。

## 目录

1. 公开原始案例：Claude of Duty
2. 用户交互确认案例
3. 课件制作案例
4. 网站产品案例
5. 后端工程案例
6. 写作案例
7. 不适用反例
8. 执行环境准入案例

## 1. 公开原始案例：Claude of Duty

这是 Matt Shumer 公开的原始案例。它的价值在于极短：它给出高标杆、允许自主拆分、分离 Builder/Critic，并要求反复对比真实产物。其中 `/loop` 和 `ultracode` 是环境相关命令，不要默认复制到其他工具。

```text
I want you to build a first-person shooter at the level of the most recent Call of Duty games. It should be utterly perfect, visually beautiful, with every single thing done at AAA quality—from textures to physics to anything you could think of.

Fan out sub-agents and have sub-agents tackle each one individually so that the game is utterly perfect. You should /loop on each item and have a separate sub-agent check it visually to ensure it looks triple A. That separate sub-agent should be a really harsh critic, and if it doesn't look triple A, it should keep going.

Don't stop until each sub-agent is utterly wowed with the quality when compared with the actual Call of Duty game. It should literally compare them side by side blind and say which one looks better. Do this in ThreeJS. /loop until it's utterly perfect. Fan out sub-agents and ultracode.
```

来源：<https://github.com/mshumer/Claude-of-Duty/blob/main/prompt.md>

## 2. 用户交互确认案例

### 用户初始需求

```text
帮我写一个 Gauntlet Loop Prompt，我想做一个很高级的宠物友好地图网站。
```

### Skill 应先帮用户确认

```text
这段最终提示词会放在 WorkBuddy 里运行吗？如果不是，请告诉我工具名。
```

用户回答“WorkBuddy”后，Skill 自行核对当前工具说明，不要让用户判断 subagent 或 Goal。然后展示：

```text
准入判断：任务适合；当前 WorkBuddy 已核验可检查真实产物并调用独立子智能体，长时间自动续跑能力按当前工具说明判定。
目标：在现有项目中交付一个手机和桌面浏览器均可完整操作的宠物友好地图，让用户能顺畅完成地点查找、筛选和详情查看，并遵守项目现有技术与数据约束。
参照标杆：尚未确认。候选：①用户提供的 Figma/截图；②一个可直接访问的优秀地图产品；③关键用户流程与可用性验收标准。推荐①，主要比较桌面/手机响应式版式、地图可读性、筛选反馈和核心流程完成度。

请确认两点：上述目标是否准确？参照标杆是否选用你提供的 Figma/截图？
```

关键点：对用户只暴露两个需要确认的核心决策：目标和参照标杆。其他信息由 Skill 整理进这两项，不要生成长表单。

## 3. 课件制作案例

### 已确认条件

- 目标：根据详细讲稿和本章素材，制作 Obsidian Excalidraw 录屏课件。
- 标杆：用户指定的优秀章节成品及其实际渲染图。
- 环境：已核验支持真实产物检查、独立 subagent 和多轮续跑的 Codex。

### 生成的 Prompt

```text
根据本章详细讲稿、素材和项目内的课件 Skill，制作一套适合边讲边拖动画布演示的 Obsidian Excalidraw 课件。以我提供的优秀章节成品和实际渲染图为主要质量标杆，直接比较信息层级、字号可读性、留白、单幕主题和讲解节奏，同时遵守项目内的格式规范。

你是 Lead Agent，只负责维持整体目标、自主拆分、调度和整合，不得包办实现或兼任 Critic。为每个重要部分启动独立 Builder 子智能体；每轮另启一个全新、上下文隔离的 Critic 子智能体，只给它目标、标杆、规范和实际 `.excalidraw.md` 及渲染图，不给 Builder 的解释。如果我们的产物在直接对比中落后，Critic 只指出最大的有意义差距并送回 Builder 子智能体继续修正，直到达到标杆或我停止。长时间运行时维护一份简单的可查看进度记录，并在主要改进波次后检查整章风格与节奏是否一致。
```

## 4. 网站产品案例

### 已确认条件

- 目标：在现有代码库中完成宠物友好地图的核心产品流程。
- 标杆：用户提供的桌面端/移动端 Figma 和交互原型。
- 环境：已核验支持真实产物检查、独立 subagent 和多轮续跑的 Codex。

### 生成的 Prompt

```text
在现有代码库中完成宠物友好地图的核心产品流程，使用户能在桌面端和移动端顺畅完成搜索、地图浏览、条件筛选和地点详情查看。以我提供的 Figma 画面和可操作交互原型为主要质量标杆，对比真实页面截图和完整用户流程，而不是只检查代码。

你是 Lead Agent，只负责维持整体目标、自主拆分、调度和整合，不得包办实现或兼任 Critic。为每个重要部分启动独立 Builder 子智能体；每轮另启一个全新、上下文隔离的 Critic 子智能体，直接操作运行中的产品、检查响应式截图并与固定 Figma 画面盲测对比，不看 Builder 的解释。当实现落后时，Critic 只指出当前最大的有意义差距并送回 Builder 子智能体，继续循环到完整流程和视觉结果达到标杆或我停止。
```

## 5. 后端工程案例

### 已确认条件

- 目标：将现有数据导入 API 改造为可承受生产流量的稳定服务。
- 标杆：可重复运行的正确性、故障恢复和延迟验收套件。
- 环境：已核验支持运行测试、独立 subagent 和多轮续跑的 Codex。

### 生成的 Prompt

```text
将现有数据导入 API 改造为可承受生产流量的稳定服务。以我提供的验收套件为质量标杆：所有正确性和重复执行测试必须通过，注入中断后不得产生数据损坏或重复写入，并在指定数据集上达到给定的 p95 延迟目标。

你是 Lead Agent，只负责维持整体目标、追踪真实执行路径、自主拆分、调度和整合，不得包办实现或兼任 Critic。为每个重要部分启动独立 Builder 子智能体；每轮另启一个全新、上下文隔离的 Critic 子智能体，直接运行固定测试、故障注入和基准测试，不接受 Builder 的总结。当结果未达标时，Critic 只找出当前最大的可证明差距并送回 Builder 子智能体；重复这个循环，直到完整验收套件通过或我停止。
```

## 6. 写作案例

### 已确认条件

- 目标：把一份零散的调研笔记写成适合初学者阅读的分析文章。
- 标杆：用户指定的三篇参考文章中的信息压缩率、论证清晰度和例子密度，不模仿作者身份化风格。
- 环境：已核验支持读取真实成稿、启动独立 subagent 和多轮续跑的 Codex 或 Claude Code。

### 生成的 Prompt

```text
把我提供的调研笔记写成一篇面向初学者、但不牺牲准确性的分析文章。以三篇参考文章的信息压缩率、论证清晰度和例子密度为质量标杆，但不复制它们的原句或模仿作者的身份化声音。

你是 Lead Agent，只负责维持整体目标、自主决定文章路线、拆分、调度和整合，不得包办起草或兼任 Critic。为每个重要部分启动独立 Builder 子智能体起草；每轮另启一个全新、上下文隔离的 Critic 子智能体，直接阅读成稿和固定参考文章，判断哪一方在清晰度和信息密度上更强，不看 Builder 的解释。如果我们的文章落后，Critic 只指出当前最大差距并送回 Builder 子智能体；持续循环到成稿达到标杆或我停止。
```

## 7. 不适用反例

### 反例 A：任务过小

```text
把这个文件改名为 report.md。
```

这是一次性、可确定的操作，启动多个 Builder/Critic 只会增加成本。应直接执行或生成普通操作提示词。

### 反例 B：标杆尚不可检查

```text
帮我写一篇全世界最震撼的文章。
```

“最震撼”无法直接比较。Skill 应先询问受众、用途和参考作品，或提出可检查的情感强度、论证清晰度、读者行动等标准，再请用户确认。

### 反例 C：标杆入口过宽或品类错位

```text
以某个 AI 公司首页作为个人博客的全部标杆，比较炫酷感、文章阅读、长期内容管理和性能。
```

首页可能只证明视觉方向，不能证明长文阅读、内容发现或维护流程。应锁定具体首页画面负责视觉，再补同一产品的具体文章页或内容目录负责阅读与发现，并把性能、减动效等写成可重复测试。候选页面必须实际检查后才能推荐。

## 8. 执行环境准入案例

### 完全适合

```text
任务适用性：适合。产物是可运行网站，有可访问的 Figma 与可测试的用户流程。
环境能力：可修改代码、操作浏览器、生成截图；可启动独立 subagent，等待并向其发送后续任务；可创建/查询/更新 Goal，并能保持长运行状态。
准入结论：完全适合。
```

此时可在长任务的最终 Prompt 中用一句短指令要求 Lead Agent 建立整体 Goal，并完整运行 Builder/Critic 循环；短任务不要因工具存在而自动加入 Goal。

### 分阶段适合

```text
任务适用性：适合。
环境能力：可操作产物且可启动独立 subagent，但没有 Goal 工具，且对话可能在一轮后停止。
准入结论：分阶段适合。
```

此时应先向用户说明：可以生成分阶段 Gauntlet Prompt，但需使用 `workbench.md` 保存进度，且可能需要用户继续发出“恢复下一轮”指令。

### 待确认

```text
任务适用性：适合。
环境能力：用户已回答“在 WorkBuddy 运行”；Skill 当前无法读取该会话的子任务和持续运行能力说明，用户也回答“不知道是否会自动开启多个独立子任务”。
准入结论：待确认。
```

此时不要把 subagent、fresh context 或 Goal 术语丢给用户自行判断。用户坚持继续时，只生成标为“条件式降级版”的 Prompt：若支持独立 subagent，由 Lead 启动分离的 Builder 子智能体和每轮全新 Critic 子智能体；否则保存产物并由用户人工转交新 Critic 会话。人工接力不能称为完整自动 Gauntlet Loop，也不能用单 Agent 分饰三角代替。

### 不适合

```text
任务适用性：适合。
环境能力：普通聊天环境，不能打开或修改产物，不能启动独立 subagent。
准入结论：不适合。
```

此时不要输出看似完整但无法执行的 Gauntlet Loop Prompt。建议更换到 Codex、Claude Code 或其他具备工具与独立 Agent 能力的环境，或降级为单 Agent 迭代提示词。

### 外部环境证据不足

```text
环境资料只说明“支持多个 Agent”“任务可保存”，未证明 Lead 能在一次任务内启动独立新鲜上下文、等待结果、重新启动下一轮，也未证明保存后能在无人输入时自主继续。
```

此时判为“待确认”，不要把多个顶层对话等同于可编排 subagent，也不要把可恢复对话等同于长时间自主循环。用户选择继续不等于工具能力已被证实；最终 Prompt 不得凭产品名写入 `delegate`、`spawn` 等具体命令。可用能力中性的条件句生成条件式降级版本，例如：

```text
若环境支持独立子智能体，由 Lead 为每个重要部分启动 Builder 子智能体，并为每轮评审另启一个不含 Builder 历史的全新 Critic 子智能体；否则保存真实产物和固定标杆，暂停并请用户把它们交给一个新 Critic 会话，再将最大差距送回下一阶段。不要把这种人工接力称为完整的自动 Gauntlet Loop，也不要用单一 Agent 分饰 Lead、Builder、Critic。
```

只有实际安装测试或官方能力说明证明了独立 subagent、产物检查与自主续跑后，才升级结论并使用相应工具措辞。
