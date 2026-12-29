# Codex mechanics

Use the active collaboration tool schema as the execution contract. Select the
child model and effort using the task and quota criteria in the entrypoint,
then pass both explicitly where supported. Omitting fields can inherit the
parent's route; omit them only when the effective settings match the deliberate
selection. Do not import a benchmark ranking or fixed escalation ladder.

After rejection or service failure, apply [routing failure](routing-failure.md)
before a native launch. A fresh packet with `fork_turns="none"` and explicit
supported model/effort fields avoids accidental parent inheritance. A full fork
needs a deliberate matching selection and known effective parent settings;
the failed routing call cannot establish them.

For a semantic role, choose the requested capability boundary independently of
model choice. Use only combinations exposed by the current tool and distinguish
configured settings from an observed role/model/permission binding.

The published reading profiles disable shell and connectors and mark shell
oracles, skill loading and workspace reading and search unavailable: Codex reads
files only through its shell. A role file cannot turn off goals or further
delegation, so the profile's instructions alone forbid them. Carry the text of
the frozen artifacts, audit criteria and snapshot-bound receipts in the packet
rather than paths or rerun gates. A file sandbox alone does not prohibit MCP
task or memory writes. The profile hook denies tools outside its reading list
when the native role or exact worker identity is observed. Parent session alone
never identifies a reviewer. Hooks must be trusted; absent role identity or a
skipped hook leaves enforcement unverified. Confirm it in a fresh client.

Choose the smallest sufficient context. A self-contained review packet normally
uses no conversation inheritance. Use a bounded recent-turn count for a needed
delta. In this client's current collaboration schema, omitted `fork_turns` or
`fork_turns="all"` inherits model and effort and does not accept overrides. For
an explicit selection, use `fork_turns="none"` with a self-contained packet or
a supported positive recent-turn count; pass `model` and `reasoning_effort`.
Use full inheritance only when full continuity is material and the inherited
settings also fit the task and budget. Do not discard a cheaper sufficient
selection just to copy history. Recheck the callable schema if that changes.

## Contents

- [Route-table launches](#route-table-launches)
- [Launches from a subagent](#launches-from-a-subagent)
- [What a worker sees](#what-a-worker-sees)
- [Workers and waits](#workers-and-waits)
- [Model upgrades and API boundaries](#model-upgrades-and-api-boundaries)

## Route-table launches

With a [route table](route-table.md) configured, start `task_name` with the class
name, then an underscore, the child's [name](../SKILL.md#name-each-child) and its
purpose in the field's underscore form (`code_parser_errors_fix`). The hook reads
the class and checks the field's characters (lowercase ASCII letters, digits
and underscores). Pass that class's `model` and
`reasoning_effort` with `fork_turns="none"` or a bounded positive recent-turn
count. Omitted or `"all"` fork turns inherit the
parent's settings and ignore the requested ones, so the hook refuses them. A
custom agent file that sets `model` or `model_reasoning_effort` outranks the
call; the hook reads the project's and the user's `.codex/agents/<agent_type>.toml`
and refuses a pinned value that differs from the class's pair. A type in
`pipeline.unrouted_agents` is not checked.

Without a table, start with the child's name (`parser_errors_fix`). In either
case, after a resume, a path absent from `list_agents` can still be taken.
The hook cannot see reservations. If `spawn_agent` says the agent path
`already exists`, check earlier assignments and results before retrying.
Reuse completed work or follow up with the original child for a correction.
For distinct work, retry with the distinguishing detail in `task_name`
(`write_parser_public_guide` instead of `write_parser_guide`), keeping the
same class and settings. A route admission alone does not confirm a launch.

The Assay plugin registers `PreToolUse` for Codex, and current Codex
documentation lists `spawn_agent` among the local function tools that hook can
refuse. It reads the
configuration named by `ASSAY_ROUTING_CONFIG` or by the plugin's `routing.json`
binding, see [bind the configuration](route-table.md#bind-the-configuration-to-the-hooks). The check reads only `task_name`, `agent_type`, `model`,
`reasoning_effort` and `fork_turns`; it never needs the message, which Codex
session files store encrypted. An untrusted hook is skipped without an error,
so confirm the refusal once in a fresh session after installing or upgrading.
Codex can report a namespaced collaboration call to the hook as
`collaborationspawn_agent`. Assay recognizes that exact name as well as
`spawn_agent`, retaining the native name in event evidence. It does not infer a
spawn from an arbitrary tool-name suffix. Verify that a forbidden call creates
no worker and a neighboring allowed class still launches; a loaded hook alone
does not establish either result.

## Launches from a subagent

Codex documents no guaranteed caller field in `PreToolUse` input, and a
subagent's hooks report the parent's session. Some builds supply the agent
ID and type on a child's edit. That does not establish who made every
spawn call. The client setting is `agents.max_depth` in
`config.toml`; its documented default, `1`, would let the root spawn children
and stop children from spawning. It does not hold on codex-cli 0.171.0: on
2026-11-25, with `[agents] max_depth = 1` set, a child at depth 1 called
`spawn_agent` and its grandchild at depth 2 ran and answered, with no warning
about the key. Public reports describe the same on earlier versions. The ban on
a child's own delegation therefore rests on the instructions alone. Keeping the
setting is harmless and takes effect if the client starts enforcing it; confirm
in a fresh session that a child's `spawn_agent` call fails before relying on it.

The reminder alone enforces nothing; the launch check above is the hook's guard.

## What a worker sees

A child inherits the parent's sandbox, approvals, MCP servers and skills; a
custom agent file can only disable single skills
([subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)). Its
context lists each skill by name and a short path whose root alias (`r1`) stands
in a table above the list; the list can leave some out to fit its
[budget](https://learn.chatgpt.com/docs/build-skills). A failed read of a
`SKILL.md` is therefore a wrong path first and a lack of access second. In one
owner's sessions of 1-23 December 2026, 3 of 485 children asked for a skill
outside Assay in a folder they made up, such as `skills/openai-docs` for
`skills/.system/openai-docs`. All three had full file access and the right path
in their list. So the packet gives the
[absolute path](packet-contracts.md#skills-and-authority).

MCP tools arrive deferred: the child sees the server's name and has to look the
tool up, in `ALL_TOOLS` inside `exec`. A child that reported a tool missing had
its server on that list and had not looked. Name the server and the tool in the
packet, and take "no such tool" as an answer only with the lookup shown.

## Workers and waits

Apply the [first-use check](../SKILL.md#verify-and-finish) to a message from
a running worker even if no hook speaks when it arrives. A launch reminder
cannot establish what the parent received or used. If a correction arrives
after a decision, report that use and its repair separately.

A spawned worker shares the filesystem unless an isolated checkout has been
prepared. Set its actual root and owned scope; a prompt saying "isolated" does
not create a worktree or isolate services.

Wait through the native event-driven mechanism. A timeout is not evidence of a
stall. Use status listing for recovery or terminal reconciliation, and follow
up for a new decision or repair delta. Resume only the stable identity returned
by the tool. Creating a separate user-facing task is distinct from spawning a
subagent; preserve the user's requested surface.

## Model upgrades and API boundaries

Use [registered guidance](model-guidance.md) for its declared models, surfaces
and conditions. An Astra-specific prompt observation is not a rule for Sol or
Luna. Reconfirm runtime IDs and supported efforts after an upgrade; identical
effort labels are not evidence of equal compute, quality or subscription cost.
Do not turn a model's API effort range into a native tool capability declaration.

When the task actually involves a direct API adapter, the
[GPT-6 migration guide](https://developers.openai.com/api/docs/guides/latest-model/gpt-6-astra#gpt-6-astra-update-api-and-model-parameters)
recommends Responses for tools; its Sol/Luna Chat Completions function-calling
support is restricted to `reasoning_effort: none`. This API limitation does not
establish a failure or supported override in the active native Codex client.
Check the adapter and endpoint in use before prescribing a migration. Routing
one native child does not authorize editing an API adapter or global settings.

Primary references: [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents),
[Codex hooks](https://learn.chatgpt.com/docs/hooks) and the
[configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference).
Consult current documentation and the active schema when a capability is
unclear; this reference records mechanics, not persistent model recommendations.
