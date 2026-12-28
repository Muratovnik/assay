<div align="center">

<img src="docs/images/assay-mark.svg" width="72" height="72" alt="">

# Assay

一套以研究为基础、通过 A/B 测试改进的编程智能体技能。

[English](README.md) · [Русский](README.ru.md) · **简体中文**

[![checks](https://img.shields.io/github/check-runs/Muratovnik/assay/main?label=checks&style=flat-square)](https://github.com/Muratovnik/assay/actions/workflows/check.yml)
[![release](https://img.shields.io/github/v/release/Muratovnik/assay?style=flat-square)](https://github.com/Muratovnik/assay/releases)
[![license](https://img.shields.io/github/license/Muratovnik/assay?style=flat-square)](LICENSE)

![深色岩石的切面中露出一条金脉。](docs/images/assay-hero.webp)

[安装](#安装) · [快速开始](#快速开始) · [全部技能](skills/README.md)

</div>

## 能做什么

顾客点了两次「支付」，系统就生成了两笔订单。可以让智能体分步排查。

- [追踪下单流程](skills/product-flow-mapping/SKILL.md)，从首次点击一直跟到请求重试。
- [检验修复方案](skills/critical-discussion/SKILL.md)。首次点击后禁用「支付」按钮，能防止客户端在超时后自动重试吗？
- [编写回归测试](skills/test-writing/SKILL.md)，确保重试产生重复订单时测试会失败。
- [审查修复](skills/independent-audit/SKILL.md)，检查首次请求成功但响应丢失的情况。

<details>
<summary><strong>按任务选择技能</strong></summary>

| 技能 | 请求示例 |
| --- | --- |
| [critical-discussion](skills/critical-discussion/SKILL.md) | 如果大多数请求都不同，缓存还有用吗？ |
| [evidence-research](skills/evidence-research/SKILL.md) | 查阅发布说明和代码，找出何时开始默认启用这个选项。 |
| [research-driven-change](skills/research-driven-change/SKILL.md) | 比较仍在维护的替代库，制定迁移计划。 |
| [product-flow-mapping](skills/product-flow-mapping/SKILL.md) | 列出付款失败和重试时用户看到的内容。 |
| [software-architecture](skills/software-architecture/SKILL.md) | 下单和退款共用的计价规则应该放在哪里？ |
| [implementation-planning](skills/implementation-planning/SKILL.md) | 规划兼容新旧客户端的数据结构变更。 |
| [code-change](skills/code-change/SKILL.md) | 重试时沿用原订单号。 |
| [ui-delivery](skills/ui-delivery/SKILL.md) | 提交失败时，保留用户在结账页输入的地址。 |
| [test-writing](skills/test-writing/SKILL.md) | 编写能发现重试生成重复订单的测试。 |
| [test-audit](skills/test-audit/SKILL.md) | 这些测试会漏掉哪些运费计算错误？ |
| [independent-audit](skills/independent-audit/SKILL.md) | 对照需求检查补丁，列出遗漏，不修改文件。 |
| [technical-writing](skills/technical-writing/SKILL.md) | 为首次安装的用户重写安装指南。 |
| [text-writing](skills/text-writing/SKILL.md) | 向顾客解释重复扣款的退款情况。 |
| [audience-research](skills/audience-research/SKILL.md) | 了解哪些人核对账单时遇到了困难，以及他们现在怎么处理。 |
| [content-strategy](skills/content-strategy/SKILL.md) | 哪些读者问题值得单独写一篇文章，哪些适合在现有指南中补充说明？ |
| [distribution-planning](skills/distribution-planning/SKILL.md) | 我们可以在哪里介绍这个工具？演示什么？什么情况下应该暂缓发布？ |
| [community-engagement](skills/community-engagement/SKILL.md) | 读者复现了错误。请起草回复，并说明如何跟进验证。 |
| [product-adoption](skills/product-adoption/SKILL.md) | 新用户能否完成示例，并独立完成下一个任务？ |
| [impact-analysis](skills/impact-analysis/SKILL.md) | 新指南对读者有帮助吗？还是只带来了更多评论？ |
| [instruction-maintenance](skills/instruction-maintenance/SKILL.md) | 精简项目说明，保留全部发布条件。 |
| [skill-evaluation](skills/skill-evaluation/SKILL.md) | 找出技能被无关请求触发的原因。 |
| [retrospective](skills/retrospective/SKILL.md) | 找出最近几次会话中反复出现的延误原因。 |
| [route-subagents](skills/route-subagents/SKILL.md) | 将审查任务分给独立的审查者，并核对他们的结论。 |

</details>

我们依据[有关软件工程、人工智能和受众反应的研究](docs/research/README.md)设计技能，并[在同一任务上比较技能的不同版本](https://github.com/Muratovnik/assay/releases/tag/v0.51.1)，观察修改如何影响智能体的决策。

## 安装

从下方选择客户端，或在项目目录中使用 Node.js 运行以下命令安装全部技能。

```sh
npx skills add Muratovnik/assay --skill "*"
```

<details>
<summary><strong>Codex</strong> · 插件或项目技能</summary>

插件的[提醒和委派前检查](docs/how-to/hooks.md)需要能通过 `python` 调用的 Python 3.11+。

安装插件时，请运行以下两条命令并重启 Codex。如果想用菜单安装，只运行第一条命令，再打开 `/plugins` 安装 **Assay**。

```sh
codex plugin marketplace add Muratovnik/assay
codex plugin add assay@assay
```

[验证插件或添加智能体配置](docs/zh-CN/install.md#codex)。

如果只想为当前项目安装技能，无需钩子，请改用以下命令。

```sh
npx skills add Muratovnik/assay -a codex --skill "*"
```

</details>

<details>
<summary><strong>Claude</strong> · Claude Code 或 Claude.ai</summary>

**Claude.ai** · [将单个技能打包为 ZIP 并上传](docs/zh-CN/install.md#导入单个技能)。

**Claude Code** · 插件的[提醒和委派前检查](docs/how-to/hooks.md)需要能通过 `python` 调用的 Python 3.11+。在终端执行以下命令。如需仅在当前仓库中使用，请在第二条命令后加上 `--scope local`。

```sh
claude plugin marketplace add Muratovnik/assay
claude plugin install assay@assay
```

如果已打开 Claude Code，也可以直接在对话中逐条输入以下命令。

```text
/plugin marketplace add Muratovnik/assay
/plugin install assay@assay
```

开启新会话或运行 `/reload-plugins`。

如果只想为当前项目安装技能，无需钩子，请改用以下命令。

```sh
npx skills add Muratovnik/assay -a claude-code --skill "*"
```

</details>

<details>
<summary><strong>Gemini</strong> · 网页版、Mac 或 Gemini CLI</summary>

**网页版或 Mac** · [准备 `test-audit` 目录](docs/zh-CN/install.md#导入单个技能)，然后在 **Customize → Skills → Create → Upload** 中选择该目录。

**Gemini CLI** · 选择一条命令。安装到个人目录时使用内置安装工具。

```sh
gemini skills install https://github.com/Muratovnik/assay.git --path skills
```

安装到当前项目时使用 `npx`。

```sh
npx skills add Muratovnik/assay -a gemini-cli --skill "*"
```

在 Gemini CLI 中运行 `/skills reload` 和 `/skills list`，查找 `test-audit`。

</details>

<details>
<summary><strong>Google Antigravity</strong> · 当前项目</summary>

```sh
npx skills add Muratovnik/assay -a antigravity --skill "*"
```

用 `npx skills list` 检查安装结果。

</details>

<details>
<summary><strong>Cursor</strong> · 当前项目</summary>

```sh
npx skills add Muratovnik/assay -a cursor --skill "*"
```

用 `npx skills list` 检查安装结果。

</details>

<details>
<summary><strong>GitHub Copilot</strong> · 个人安装</summary>

```sh
npx skills add Muratovnik/assay -g -a github-copilot --skill "*"
```

用 `npx skills list -g` 检查安装结果。

[如需在 VS Code 项目中共享，请将技能目录复制到 `.github/skills/`。](docs/zh-CN/install.md#手动安装)

</details>

<details>
<summary><strong>OpenCode</strong> · 当前项目</summary>

```sh
npx skills add Muratovnik/assay -a opencode --skill "*"
```

用 `npx skills list` 检查安装结果。

</details>

[手动安装](docs/zh-CN/install.md#手动安装) · [安装单个技能](docs/zh-CN/install.md#单个技能) · [升级](docs/zh-CN/install.md#升级) · [卸载](docs/zh-CN/install.md#卸载)

## 快速开始

开启新会话。如果客户端有技能选择器，请选中 `test-audit`。

```text
用 test-audit 检查这两个测试。订单金额达到或超过 50 美元即可免运费。

assert free_shipping(49) is False
assert free_shipping(51) is True

这两个测试可能漏掉什么错误？给出一个能发现它的测试。
```

预期答案是 `assert free_shipping(50) is True`。即使代码写成 `total > 50`，
原来的两个测试仍会通过。只有金额恰好为 50 美元时，`>` 和 `>=` 的结果才不同。

[跟随真实补丁，从补上缺失的测试到验证修复](docs/examples.md)。

---

[安装指南](docs/zh-CN/install.md) · [项目设置](docs/how-to/project-conditions.md) · [参与贡献](CONTRIBUTING.zh-CN.md) · [安全](SECURITY.zh-CN.md) · [MIT 许可证](LICENSE)
