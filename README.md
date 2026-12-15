<div align="center">

<img src="docs/images/assay-mark.svg" width="72" height="72" alt="">

# Assay

Skills that help Claude Code, Codex, Cursor, and Gemini CLI check code changes against your requirements.

**English** · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

[![Checks](https://img.shields.io/github/actions/workflow/status/Muratovnik/assay/check.yml?branch=main&label=checks&style=flat-square)](https://github.com/Muratovnik/assay/actions/workflows/check.yml)
[![Release](https://img.shields.io/github/v/release/Muratovnik/assay?style=flat-square)](https://github.com/Muratovnik/assay/releases)
[![License](https://img.shields.io/github/license/Muratovnik/assay?style=flat-square)](LICENSE)

![A slice of dark rock reveals a vein of gold running through the sample.](docs/images/assay-hero.webp)

[Install](#install) · [Try an example](#quick-start) · [Browse the skills](skills/README.md)

</div>

## What you can do

**Would your tests catch a one-character bug?** Suppose shipping is free on
orders of $50 or more. Tests just below and just above that amount still pass
if someone changes `total >= 50` to `total > 50`. Only an order right at the
threshold exposes the mistake.

Each Assay skill gives your agent instructions for a specific task and tells
it what evidence to bring back. Pick a skill for the part of the change
you're working on.

- [Trace the checkout flow](skills/product-flow-mapping/SKILL.md) to find every place a customer sees the fee.
- [Audit the tests](skills/test-audit/SKILL.md) to show which pricing mistakes they would miss.
- [Fix the calculation](skills/code-change/SKILL.md) and [write a test](skills/test-writing/SKILL.md) that fails on the old code.
- [Review the patch](skills/independent-audit/SKILL.md) against the original issue without editing any files.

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
| [instruction-maintenance](skills/instruction-maintenance/SKILL.md) | Shorten our project instructions while keeping every release condition. |
| [skill-evaluation](skills/skill-evaluation/SKILL.md) | Find out why a skill activates on unrelated requests. |
| [retrospective](skills/retrospective/SKILL.md) | Review recent sessions for recurring delays and propose changes. |
| [route-subagents](skills/route-subagents/SKILL.md) | Split an authorized review between independent readers and check their findings. |

</details>

## Install

[Codex](#codex) · [Claude Code](#claude-code) · [Cursor](docs/install.md#cursor) · [GitHub Copilot](docs/install.md#github-copilot) · [OpenCode](docs/install.md#opencode) · [Gemini CLI](#gemini-cli) · [Manual setup](docs/install.md#manual-installation)

Choose **one method per client**. The GitHub plugins include all skills and
hooks that remind the agent to use them and can block subagent launches.
For just the instructions and supporting files, choose [skills only](#skills-only).

[Review the scripts](SECURITY.md) before installing. Plugin hooks need Python
3.11+ as `python`. See [hook setup](docs/how-to/hooks.md) for trust settings,
delegation rules and the `markdown-it-py` dependency for explicit skill choices.

### Codex

Run in a terminal, then restart Codex and type `$` to find `test-audit`.

```sh
codex plugin marketplace add Muratovnik/assay
codex plugin add assay@assay
```

Prefer the plugin browser? Run just the first command, then open `/plugins`
in Codex and install **Assay** from the **Assay** marketplace.
[Check hook trust or add the two optional agent profiles](docs/install.md#codex).

### Claude Code

The default install covers all your projects. For [one repository](docs/install.md#claude-code),
add `--scope local` to the second command.

Run in a terminal, then start a new session. The plugin includes two read-only
agents for reviewing evidence and researching official documentation.

```sh
claude plugin marketplace add Muratovnik/assay
claude plugin install assay@assay
```

<details>
<summary>Already in Claude Code? Use these chat commands instead</summary>

Enter one line at a time, then run `/reload-plugins` or start a new session.

```text
/plugin marketplace add Muratovnik/assay
/plugin install assay@assay
```

</details>

### Skills only

With Node.js and `npx`, run this from your project. Choose your client and
review the destination. The full collection keeps links between skills working.

```sh
npx skills add Muratovnik/assay --skill "*"
```

<details>
<summary>Cursor, GitHub Copilot, OpenCode or a single skill</summary>

**Cursor** · current project

```sh
npx skills add Muratovnik/assay -a cursor --skill "*"
```

**GitHub Copilot** · your account on this machine

```sh
npx skills add Muratovnik/assay -g -a github-copilot --skill "*"
```

**OpenCode** · current project

```sh
npx skills add Muratovnik/assay -a opencode --skill "*"
```

**Try one skill** · choose your client when prompted. Checks from other skills
will be unavailable.

```sh
npx skills add Muratovnik/assay --skill test-audit
```

</details>

Without Node.js, [copy skill folders from a release](docs/install.md#manual-installation).
If you edit Assay itself, [link your checkout](docs/install.md#the-symlink-installer).

### Gemini CLI

Gemini also reads `.agents/skills/`. If `/skills list` already shows Assay's
skills, skip this step. Otherwise install for your account, or add
`--scope workspace` for this project only.

```sh
gemini skills install https://github.com/Muratovnik/assay.git --path skills
```

Review the prompt. After installation, run `/skills reload` and `/skills list` in Gemini.

[Check the installation](docs/install.md#check-what-a-session-can-use) · [Update](docs/install.md#upgrading) · [Uninstall](docs/install.md#uninstalling)

## Quick start

Open a fresh session. If your client has a skill picker, select `test-audit`
there (in Codex CLI, type `$`). Paste this example. You don't need a checkout
or a test runner.

```text
Use test-audit to review the only tests for this rule.
Shipping is free on orders of $50 or more. Totals are in dollars.

assert free_shipping(49) is False
assert free_shipping(51) is True

What bug could slip through? Give me one test that would catch it.
```

Look for `assert free_shipping(50) is True` and an explanation of why the
strict `>` comparison would fail that test. The example gives the agent no
implementation, so it can identify a gap in the tests but can't tell you
whether the bug exists in the code.

For your own project, give the agent the requirement and the path to the
tests. Ask it to point to the assertion that would fail if the rule broke.
If the client didn't load the skill, [check which copy it can see](docs/install.md#check-what-a-session-can-use).

For a real patch, [follow a bug from a missing test to a verified fix](docs/examples.md).
The examples use the same change to practise test design, code review, and
planning from primary sources.

## Documentation

- [Installation guide](docs/install.md) · [Upgrade a linked installation](docs/how-to/upgrade-linked-install.md)
- [Describe your project's constraints](docs/how-to/project-conditions.md) · [Protect tests and check settings](docs/how-to/project-guards.md)
- [How Assay fits together](docs/architecture.md) · [How clients discover skills](docs/explanation/discovery-topology.md)

## Limits

- Clients choose skills differently. Even if a skill loads, the agent can
  miss a step. Check its evidence. [Repository checks](docs/evaluation.md)
  validate the collection without running a model.
- Assay has no telemetry and requires no account of its own. The optional
  [benchmark server](skills/route-subagents/references/benchmark-routing.md)
  can fetch public data if you configure it.
- An agent may read repository files, web pages, or session logs during a
  review. Treat those sources as untrusted and inspect proposed changes
  before applying them.

## Contributing

[Open an issue](https://github.com/Muratovnik/assay/issues) or see the
[contribution guide](CONTRIBUTING.md) and [authoring rules](AGENTS.md).
[Report security issues privately](SECURITY.md#reporting-a-vulnerability).

## License

[MIT](LICENSE)
