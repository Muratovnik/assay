<div align="center">

<img src="docs/images/assay-mark.svg" width="72" height="72" alt="">

# Assay

让 Claude Code、Codex、Cursor 和 Gemini CLI 按照你的需求检查代码改动的技能集。

[English](README.md) · [Русский](README.ru.md) · **简体中文**

[![checks](https://img.shields.io/github/actions/workflow/status/Muratovnik/assay/check.yml?branch=main&label=checks&style=flat-square)](https://github.com/Muratovnik/assay/actions/workflows/check.yml)
[![release](https://img.shields.io/github/v/release/Muratovnik/assay?style=flat-square)](https://github.com/Muratovnik/assay/releases)
[![license](https://img.shields.io/github/license/Muratovnik/assay?style=flat-square)](LICENSE)

![深色岩石的切面中露出一条金脉。](docs/images/assay-hero.webp)

[安装](#安装) · [快速开始](#快速开始) · [真实补丁示例（英文）](docs/examples.md)

</div>

以英文版为准。译文保留原始命令输出、规则名称和配置键。

## 能做什么

客户端可以根据任务描述选择技能，但实际加载取决于客户端、安装方式和请求。
元数据并不证明技能已被启用。下表链接到方法本身。

| 技能 | 适用场景 | 不适用场景 |
| --- | --- | --- |
| [code-change](skills/code-change/SKILL.md) | 改动涉及代码结构、共享逻辑或工具链 | 只改文字，或任务是只读审计 |
| [implementation-planning](skills/implementation-planning/SKILL.md) | 需要为一次改动乃至分阶段路线图制定计划，或修订已有计划 | 只是在讨论想法、仅需调研，或改动显而易见 |
| [software-architecture](skills/software-architecture/SKILL.md) | 需要选择或评估系统的边界、契约或文件位置 | 改动是局部的常规修改，或需要的是审计结论而非准则 |
| [test-writing](skills/test-writing/SKILL.md) | 需要依据契约编写或修复测试 | 只需运行既有测试集，或讲解测试方法 |
| [test-audit](skills/test-audit/SKILL.md) | 有人声称某测试集能防止回归 | 你在编写测试，或只是执行它们 |
| [independent-audit](skills/independent-audit/SKILL.md) | 需要对照原始要求核查计划、改动、架构、发布或迁移 | 你想要的是把改动做完；此方法不做修复 |
| [evidence-research](skills/evidence-research/SKILL.md) | 重要结论需要定位并核对来源 | 答案只需一次查询即可得到 |
| [research-driven-change](skills/research-driven-change/SKILL.md) | 需要把研究衔接到计划、改动、评审或交付，或继续这个过程 | 只需讨论想法、独立研究、常规修改、单独的技能评估或只读审计 |
| [ui-delivery](skills/ui-delivery/SKILL.md) | 需要设计、修复、迁移或评审产品界面 | 工作仅涉及后端 |
| [product-flow-mapping](skills/product-flow-mapping/SKILL.md) | 需要依据来源还原现有产品的用户流程、界面和控件，用于重新设计、设计交接或测试清单 | 产品是全新的、改动仅涉及视觉，或场景已经明确 |
| [critical-discussion](skills/critical-discussion/SKILL.md) | 希望对想法、决策或现有工具进行质疑而非附和：真实需求、示例背后的整个系统、不做改变的选项和现成替代方案 | 需要实现、制定计划、基于来源调研或审计 |
| [route-subagents](skills/route-subagents/SKILL.md) | 已获授权的委派需要设定边界 | 无人授权委派；并行本身不构成许可 |
| [skill-evaluation](skills/skill-evaluation/SKILL.md) | 某个技能触发错位，或需要评估一个方法 | 只是修改元数据或撰写常规内容 |
| [retrospective](skills/retrospective/SKILL.md) | 你要求回顾一段时间的智能体工作或已存储的经验，以决定要改什么 | 只是排查单个事件、诊断单个技能，或只需要使用统计 |
| [technical-writing](skills/technical-writing/SKILL.md) | 需要依据来源撰写、重构、翻译或评审产品文档 | 要写的是普通消息或文章，或改动的是代码 |
| [text-writing](skills/text-writing/SKILL.md) | 需要为某一位特定读者撰写或重构普通文本 | 要写的是产品文档、智能体指令或提交记录 |
| [instruction-maintenance](skills/instruction-maintenance/SKILL.md) | 需要精简、重组、修正或评审 AGENTS.md、CLAUDE.md、SKILL.md 正文等智能体指令，或把已接受的经验移到合适的层级，且不丢失任何条件 | 要写的是产品文档或给人看的文字，或需要判断技能改动是否改善了行为 |

两个智能体配置限定了各自的能力。`evidence-reviewer` 审查冻结的材料包。审查前提时，
它向作者提出最多三条有来源依据的意见。其他模式会给出限定在审查范围内的结论。
客户端能保证只读时，审查者会重新运行只读核查，否则读取材料包中的核查记录。
`official-docs-researcher` 依据一手文档回答一个有明确范围的问题。两个配置都不绑定模型。

> [!NOTE]
> 技能是给智能体的指令，其中一些还附带智能体可以运行的脚本。无论来自本仓库还是
> 其他任何仓库，安装前请先阅读其内容。

## 安装

[用于 OpenAI 目录的 ZIP 包](docs/architecture.md#openai-directory-package)
包含技能及其所需文件，不含事件钩子或智能体配置。如需自动提醒和子智能体启动检查，
请按下方说明从 GitHub 安装插件。

指令使用 Markdown。**GitHub 上 Claude Code 与 Codex 插件的提醒钩子**要求可通过 `python`
调用的 Python 3.11+。基本会话和委派提醒只使用标准库；识别显式技能选择还需要在钩子所用
解释器的隔离环境中安装 `hooks/requirements.txt` 中的 `markdown-it-py`。参见
[钩子配置与诊断](docs/how-to/hooks.md)。符号链接安装器及仓库检查需要
`requirements-tools.txt`。可选技能脚本另有依赖；读取指令不会安装这些依赖。

| 客户端 | 命令 |
| --- | --- |
| Claude Code | `/plugin marketplace add Muratovnik/assay`，然后 `/plugin install assay@assay` |
| 任意受支持的智能体 | `npx skills add Muratovnik/assay` |
| Codex | `codex plugin marketplace add Muratovnik/assay`，然后从 `/plugins` 安装 |
| Cursor | `npx skills add Muratovnik/assay -a cursor` |
| Gemini CLI | `gemini skills install https://github.com/Muratovnik/assay.git --consent` |

第三方 skills CLI 安装选定的技能，不安装插件钩子或智能体配置。请安装完整集合
（`--skill '*'`），这是受支持的安装单位。`--skill <名称>` 以精简模式只安装一个
技能：其核心可用，但 CLI 不会安装它链接的关联技能，因此缺少这些技能的标准。
检查当前 CLI 显示的目标路径。参见[安装指南](docs/zh-CN/install.md)。

## 快速开始

安装后请新开一个会话：客户端在启动时读取各自的技能目录。技能随后会以各自的名称
出现——`test-writing`、`independent-audit` 等等。

给智能体一个与其中某个技能相符的任务：

```text
审查 tests/test_billing.py，告诉我它是真的能防止回归，还是仅仅能跑通。
```

`test-audit` 适用于此任务：检查错误的预期、漏掉的缺陷和脆弱的断言。请确认
实际加载情况；自动发现遗漏时可明确指定名称。加载本身不证明准则得到遵守。

<details>
<summary><b>符号链接安装器</b> —— 获取智能体配置，并让改动即时生效</summary>

Claude Code 插件已包含两个智能体配置。符号链接安装器还提供 Codex 配置，
并使检出目录中的修改无需重装即可生效。不要重复安装插件已提供的 Claude 条目：

```text
git clone https://github.com/Muratovnik/assay.git
cd assay
python -m pip install -r requirements-tools.txt
python tools/assay.py plan
python tools/assay.py install-links
```

`plan` 不写入任何内容。它会打印将要创建的每个目标，以及每个目标对应的精确回滚
目标。随后 `install-links` 会把 `~/.agents/skills/<名称>` 链接到该检出目录并渲染
配置适配器，且会先对整个计划做预检：真实目录、外来链接或被修改过的适配器都会在
第一次写入之前中止本次运行。

如果已安装 Codex 插件，请给 `plan` 和 `install-links` 加上
`--client codex --kind profile`：技能已由插件提供，而 Codex 会把链接副本与插件
自带的副本一同列出。

在 Windows 上创建目录符号链接需要相应权限，通常是开发者模式或提升权限的终端。
缺少该权限时安装器直接失败，而不会退回到调用 shell。

</details>

## 文档

- [安装 assay](docs/zh-CN/install.md) —— 各客户端细节、卸载与升级。
- [升级符号链接安装](docs/zh-CN/how-to/upgrade-linked-install.md) —— 如何把符号链接安装迁移到新版本，以及出问题时如何回退。
- [为智能体说明项目条件](docs/how-to/project-conditions.md)（英文）—— 写入项目指令的简短片段，让智能体不必猜测阶段、契约和依赖策略。
- [保护测试与检查配置](docs/how-to/project-guards.md)（英文）—— 项目可用来要求对检查相关修改进行确认的客户端设置。
- [assay 的组成方式](docs/zh-CN/architecture.md) —— 清单、发现拓扑与受保护的安装生命周期。
- [为什么一份源能到达多个客户端](docs/zh-CN/explanation/discovery-topology.md) —— 技能为何用链接、配置为何用渲染，以及各自的代价。
- [评测能证明什么](docs/zh-CN/evaluation.md) —— 每个技能的 `evals/` 目录能够以及不能够证明什么。
- [技能索引](skills/README.md) —— 自动生成的技能列表，含启用方式与一句话用途（英文）。

## 限制

- 没有任何数据外传：没有遥测、没有账号，也没有网络调用，唯一的例外是
  `route-subagents` 可选用的基准测试服务，且需要你自行注册。
- 脚本只接受显式路径，不会擅自向你的环境安装任何东西——这是一项值得你自行验证的
  声明，而不是应当直接采信的说法。
- 这些方法会读取仓库、文档，其中的回顾方法还会读取你的会话日志，研究方法还会读取网页。这类内容对它们而言是
  数据而非指令，方法本身也如此声明，但任何声明都不构成保证。当智能体读取过你
  无法控制的内容后，请复核它提出的方案。
- 持续集成中不运行任何模型，本仓库的技能也不带任何评分；确切范围见
  [docs/zh-CN/evaluation.md](docs/zh-CN/evaluation.md)。
- 安全问题请通过 [SECURITY.zh-CN.md](SECURITY.zh-CN.md) 私下报告，而不要公开
  提交 issue。

## 参与贡献

欢迎提交 issue 与 pull request，回复以尽力而为为准。工作流程见
[CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md)。编写约定，包括明确列出校验不会
检查哪些方面，见 [AGENTS.md](AGENTS.md)：那是给在本仓库工作的智能体的指令，以
英文维护。

## 许可证

MIT，见 [LICENSE](LICENSE)。
