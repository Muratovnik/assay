<div align="center">

<img src="docs/images/assay-mark.svg" width="72" height="72" alt="">

# Assay

A research-driven toolkit for coding agents, refined through A/B testing.

**English** · [Русский](https://github.com/Muratovnik/assay/blob/v0.67.0/README.ru.md) · [简体中文](https://github.com/Muratovnik/assay/blob/v0.67.0/README.zh-CN.md)

[![Checks](https://img.shields.io/github/check-runs/Muratovnik/assay/main?label=checks&style=flat-square)](https://github.com/Muratovnik/assay/actions/workflows/check.yml)
[![Release](https://img.shields.io/github/v/release/Muratovnik/assay?style=flat-square)](https://github.com/Muratovnik/assay/releases)
[![License](https://img.shields.io/github/license/Muratovnik/assay?style=flat-square)](LICENSE)

![A slice of dark rock reveals a vein of gold running through the sample.](docs/images/assay-hero.webp)

[Install](#install) · [Try an example](#quick-start) · [Browse the skills](https://github.com/Muratovnik/assay/blob/v0.67.0/skills/README.md)

</div>

## What you can do

A customer clicks **Pay** twice and gets two orders. Give your agent one part of the investigation at a time.

- [Trace the checkout flow](skills/product-flow-mapping/SKILL.md) from the first click through the retry.
- [Challenge the proposed fix](skills/critical-discussion/SKILL.md). Would disabling **Pay** after the first click prevent an automatic retry after a timeout?
- [Write a regression test](skills/test-writing/SKILL.md) that fails when the retry creates another order.
- [Review the fix](skills/independent-audit/SKILL.md) for what happens if the first request succeeds but its response never arrives.

<details>
<summary><strong>Choose a skill by task</strong></summary>

| Skill | Example request |
| --- | --- |
| [critical-discussion](skills/critical-discussion/SKILL.md) | Would caching help if most requests are unique? Challenge the proposal. |
| [evidence-research](skills/evidence-research/SKILL.md) | Check the release notes and source to find when this option became the default. |
| [research-driven-change](skills/research-driven-change/SKILL.md) | Compare supported replacements for this library and plan the migration. |
| [product-flow-mapping](skills/product-flow-mapping/SKILL.md) | Trace what users see when a payment fails and they try again. |
| [software-architecture](skills/software-architecture/SKILL.md) | Where should a pricing rule shared by checkout and refunds live? |
| [implementation-planning](skills/implementation-planning/SKILL.md) | Plan a schema change that lets old and new clients run together. |
| [code-change](skills/code-change/SKILL.md) | Make retries reuse the original order ID. |
| [ui-delivery](skills/ui-delivery/SKILL.md) | Fix the checkout form so a failed submission keeps the address on screen. |
| [test-writing](skills/test-writing/SKILL.md) | Add a test that catches duplicate orders after a retry. |
| [test-audit](skills/test-audit/SKILL.md) | Which mistakes in the shipping rule would these tests miss? |
| [independent-audit](skills/independent-audit/SKILL.md) | Compare this patch with the issue and report any unmet requirements without editing files. |
| [technical-writing](skills/technical-writing/SKILL.md) | Rewrite the installation guide for someone starting with a clean checkout. |
| [text-writing](skills/text-writing/SKILL.md) | Explain the billing correction to a customer who was charged twice. |
| [audience-research](skills/audience-research/SKILL.md) | Find out who struggles to reconcile an invoice and what they do instead. |
| [content-strategy](skills/content-strategy/SKILL.md) | Which reader questions deserve a new article, and which belong in the existing guide? |
| [distribution-planning](skills/distribution-planning/SKILL.md) | Where can we share this tool, what can we show and when should we wait? |
| [community-engagement](skills/community-engagement/SKILL.md) | A reader reproduced the error. Draft a reply and decide how to follow up. |
| [product-adoption](skills/product-adoption/SKILL.md) | Can a new user finish the sample and then do the next task without help? |
| [impact-analysis](skills/impact-analysis/SKILL.md) | Did the new guide help readers, or did it just draw more comments? |
| [instruction-maintenance](skills/instruction-maintenance/SKILL.md) | Shorten our project instructions while keeping every release condition. |
| [skill-evaluation](skills/skill-evaluation/SKILL.md) | Find out why a skill activates on unrelated requests. |
| [retrospective](skills/retrospective/SKILL.md) | Review recent sessions for recurring delays and propose changes. |
| [route-subagents](skills/route-subagents/SKILL.md) | Split an authorized review between independent readers and check their findings. |

</details>

We draw on [software engineering and AI research](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/research/README.md) and [compare versions of a skill on the same task](https://github.com/Muratovnik/assay/releases/tag/v0.51.1) to see how a change affects the agent’s decisions.

## Install

Choose your client below, or use Node.js to install the full collection from your project directory.

```sh
npx skills add Muratovnik/assay --skill "*"
```

<details>
<summary><strong>Codex</strong> · Plugin or project skills</summary>

The plugin uses Python 3.11+ (`python`) for [reminders and delegation checks](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/how-to/hooks.md).

For the plugin, run both commands and restart Codex. To use the menu,
run only the first command and install **Assay** from `/plugins`.

```sh
codex plugin marketplace add Muratovnik/assay
codex plugin add assay@assay
```

[Check the plugin or add agent profiles](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/install.md#codex).

For project skills without hooks, use this instead.

```sh
npx skills add Muratovnik/assay -a codex --skill "*"
```

</details>

<details>
<summary><strong>Claude</strong> · Claude Code or Claude.ai</summary>

**Claude.ai** · [Upload one skill as a ZIP](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/install.md#import-a-single-skill).

**Claude Code** · The plugin uses Python 3.11+ (`python`) for [reminders and delegation checks](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/how-to/hooks.md). Run in a terminal. Add `--scope local` to the second command for this repository only.

```sh
claude plugin marketplace add Muratovnik/assay
claude plugin install assay@assay
```

In an open Claude Code session, you can enter these lines one at a time instead.

```text
/plugin marketplace add Muratovnik/assay
/plugin install assay@assay
```

Start a new session or run `/reload-plugins`.

For project skills without hooks, use this instead.

```sh
npx skills add Muratovnik/assay -a claude-code --skill "*"
```

</details>

<details>
<summary><strong>Gemini</strong> · Web, Mac or Gemini CLI</summary>

**Web or Mac** · [Prepare the `test-audit` folder](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/install.md#import-a-single-skill), then select it under **Customize → Skills → Create → Upload**.

**Gemini CLI** · Choose one command. For your account, use the built-in installer.

```sh
gemini skills install https://github.com/Muratovnik/assay.git --path skills
```

For this project, use `npx`.

```sh
npx skills add Muratovnik/assay -a gemini-cli --skill "*"
```

Run `/skills reload` and `/skills list` in Gemini CLI to check for `test-audit`.

</details>

<details>
<summary><strong>Google Antigravity</strong> · Current project</summary>

```sh
npx skills add Muratovnik/assay -a antigravity --skill "*"
```

Check with `npx skills list`.

</details>

<details>
<summary><strong>Cursor</strong> · Current project</summary>

```sh
npx skills add Muratovnik/assay -a cursor --skill "*"
```

Check with `npx skills list`.

</details>

<details>
<summary><strong>GitHub Copilot</strong> · Personal install</summary>

```sh
npx skills add Muratovnik/assay -g -a github-copilot --skill "*"
```

Check with `npx skills list -g`.

[For a shared VS Code project, copy the folders into `.github/skills/`.](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/install.md#manual-installation)

</details>

<details>
<summary><strong>OpenCode</strong> · Current project</summary>

```sh
npx skills add Muratovnik/assay -a opencode --skill "*"
```

Check with `npx skills list`.

</details>

[Manual setup](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/install.md#manual-installation) · [Install one skill](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/install.md#one-skill) · [Update](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/install.md#upgrading) · [Uninstall](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/install.md#uninstalling)

## Quick start

In a new session, select `test-audit` if your client has a skill picker.

```text
Use test-audit to review these tests. Shipping is free on orders of $50 or more.

assert free_shipping(49) is False
assert free_shipping(51) is True

What bug could slip through? Give me one test that would catch it.
```

Look for `assert free_shipping(50) is True`. Both original tests pass if the
code checks `total > 50`, so they miss the one price where `>` and `>=` disagree.

[Follow a real patch from a missing test to a verified fix](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/examples.md).

---

[Installation guide](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/install.md) · [Project setup](https://github.com/Muratovnik/assay/blob/v0.67.0/docs/how-to/project-conditions.md) · [Contributing](https://github.com/Muratovnik/assay/blob/v0.67.0/CONTRIBUTING.md) · [Security](https://github.com/Muratovnik/assay/blob/v0.67.0/SECURITY.md) · [MIT license](LICENSE)
