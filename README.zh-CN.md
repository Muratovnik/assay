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

[Codex](#codex) · [Claude Code](#claude-code) · [Cursor](docs/zh-CN/install.md#cursor) · [GitHub Copilot](docs/zh-CN/install.md#github-copilot) · [OpenCode](docs/zh-CN/install.md#opencode) · [Gemini CLI](#gemini-cli) · [手动安装](docs/zh-CN/install.md#手动安装)

**每个客户端只选一种方式**。GitHub 插件包含全部技能和钩子。钩子会提醒智能体
使用合适的技能，也可能阻止子智能体启动。如果只需要指令和配套文件，请选择
[仅安装技能](#仅安装技能)。

安装前请[检查脚本](SECURITY.md)。钩子需要能通过 `python` 调用的 Python 3.11+。
[钩子设置指南](docs/how-to/hooks.md)介绍了信任设置、委派规则，以及识别显式
技能选择所需的 `markdown-it-py` 依赖。

### Codex

在终端运行以下命令，重启 Codex 后输入 `$` 查找 `test-audit`。

```sh
codex plugin marketplace add Muratovnik/assay
codex plugin add assay@assay
```

想通过菜单安装？只运行第一条命令，然后在 Codex 中打开 `/plugins`，
从 **Assay** 市场安装 **Assay**。
[检查钩子信任设置或添加两个可选的智能体配置](docs/zh-CN/install.md#codex)。

### Claude Code

默认对所有项目生效。如需[仅在当前仓库](docs/zh-CN/install.md#claude-code)中使用，
请在第二条命令后加上 `--scope local`。

在终端运行以下命令，再开启新会话。插件还提供两个只读智能体，分别用于核查
证据和查阅官方文档。

```sh
claude plugin marketplace add Muratovnik/assay
claude plugin install assay@assay
```

<details>
<summary>已打开 Claude Code？也可以直接在对话中安装</summary>

逐条输入以下命令，再运行 `/reload-plugins` 或开启新会话。

```text
/plugin marketplace add Muratovnik/assay
/plugin install assay@assay
```

</details>

### 仅安装技能

如果已安装 Node.js 和 `npx`，请在项目目录中运行以下命令。按提示选择客户端，
确认安装位置。安装完整集合可保留技能之间的链接。

```sh
npx skills add Muratovnik/assay --skill "*"
```

<details>
<summary>查看 Cursor、GitHub Copilot、OpenCode 和单个技能的安装命令</summary>

**Cursor** · 当前项目

```sh
npx skills add Muratovnik/assay -a cursor --skill "*"
```

**GitHub Copilot** · 本机当前用户

```sh
npx skills add Muratovnik/assay -g -a github-copilot --skill "*"
```

**OpenCode** · 当前项目

```sh
npx skills add Muratovnik/assay -a opencode --skill "*"
```

**先试用一个技能** · 按提示选择客户端。其他技能提供的检查将不可用。

```sh
npx skills add Muratovnik/assay --skill test-audit
```

</details>

没有 Node.js 也可以[从发布版复制技能目录](docs/zh-CN/install.md#手动安装)。
如果要修改 Assay 本身，可以[链接到本地仓库](docs/zh-CN/install.md#符号链接安装器)。

### Gemini CLI

Gemini 也会读取 `.agents/skills/`。如果 `/skills list` 中已有 Assay 的技能，
请跳过此步。以下命令默认安装到个人目录。仅为当前项目安装时，请加上
`--scope workspace`。

```sh
gemini skills install https://github.com/Muratovnik/assay.git --path skills
```

确认前先查看文件列表。安装后，在 Gemini 中运行 `/skills reload` 和 `/skills list`。

[验证安装](docs/zh-CN/install.md#验证安装) · [升级](docs/zh-CN/install.md#升级) · [卸载](docs/zh-CN/install.md#卸载)

## 快速开始

开启新会话。如果客户端有技能选择器，请选中 `test-audit`。发送下面的示例，
无需准备项目文件。

```text
用 test-audit 检查这条规则仅有的两个测试。
订单金额达到或超过 50 美元即可免运费。金额单位为美元。

assert free_shipping(49) is False
assert free_shipping(51) is True

这两个测试可能漏掉什么错误？给出一个能发现它的测试。
```

预期答案是 `assert free_shipping(50) is True`。如果实现中把 `>=` 写成了 `>`，
这个测试就会失败。仅凭测试可以找出覆盖缺口，是否真的存在错误还需要查看实现。

[真实补丁示例](docs/examples.md)展示了从补上缺失的测试到验证修复的完整过程。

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
