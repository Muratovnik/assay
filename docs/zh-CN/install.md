# 安装 Assay

[English](../install.md) · [Русский](../ru/install.md) · **简体中文**

## 选择安装方式

每个客户端只选一种方式。安装前请[检查脚本](../../SECURITY.md)，
并确认是否已有同名技能。

| 需求 | 安装方式 | 安装内容 |
| --- | --- | --- |
| 自动提醒和委派前检查 | 从 GitHub 安装 [Codex](#codex) 或 [Claude Code](#claude-code) 插件 | 全部技能和钩子。Claude Code 还会获得两个智能体配置 |
| 为项目或个人安装技能 | 使用 Node.js 运行 [Skills CLI](#skills-cli)，或使用 [Gemini CLI](#gemini-cli) | 技能目录，不含插件钩子或智能体配置 |
| 在对话中使用单个技能 | [Gemini 网页版、Mac 应用或 Claude.ai](#导入单个技能) | 技能及其参考文件 |
| 无需包管理器即可使用指定版本 | [手动复制](#手动安装) | 自行维护的技能目录 |
| 直接使用本地修改，或只添加 Codex 智能体配置 | [链接本地仓库](#符号链接安装器) | 技能链接或生成的配置文件，不含钩子 |

安装完整集合可保留[技能之间的链接](../explanation/skill-composition.md)。
单个技能可以执行自己的检查。`metadata.assay-optional-skills` 列出的协作技能
不会自动安装。

钩子需要能通过 `python` 调用的 Python 3.11+。如果子智能体启动参数不符合
[模型选择规则](#子智能体的模型选择)，钩子可以阻止启动。Claude Code 的此项检查
需要 2.1.292 或更高版本。参见[依赖和信任设置](../how-to/hooks.md)。
[用于 OpenAI 目录的 ZIP 包](../architecture.md#openai-directory-package)
仅包含技能及其配套文件。

## Codex

在终端运行以下两条命令。

```sh
codex plugin marketplace add Muratovnik/assay
codex plugin add assay@assay
```

如果想使用菜单，或者 `codex plugin --help` 没有列出 `add`，请只运行第一条命令。
在 Codex CLI 中打开 `/plugins`，或在桌面应用的[插件目录](https://developers.openai.com/plugins/build/plugins)
中选择 **Assay** 来源。打开 **Assay**，选择 **Install**，然后重启 Codex。

```sh
codex plugin list --marketplace assay
```

确认 `assay@assay` 已安装并启用。在新会话中输入 `$` 查找 `test-audit`。
请单独[检查钩子权限](../how-to/hooks.md#check-the-codex-plugin-after-installation)。
如果要向 `~/.codex/agents/` 添加两个智能体配置，参见[仅安装配置的步骤](#符号链接安装器)。

### 确认插件来自 GitHub

Codex 会先下载 marketplace，再从这份副本安装插件。因此，即使 marketplace 来自 GitHub，
Codex 显示的 Assay 来源仍是本地路径，即主目录下的 `.codex/.tmp/marketplaces/assay`。
要查看真正的来源，请运行

```sh
codex plugin list --marketplace assay --json
```

| `assay@assay` 的字段 | GitHub marketplace | 你自己的检出目录 |
|---|---|---|
| `marketplaceSource.sourceType` | `git` | `local` |
| `marketplaceSource.source` | `https://github.com/Muratovnik/assay.git` | 检出目录的路径 |
| `source.url` | 下载副本的路径 | 检出目录的路径 |

GitHub 地址和版本号都不能说明安装的是哪个提交。要确认这一点，
请[将已安装的文件与发布版本比较](../how-to/hooks.md#check-the-codex-plugin-after-installation)。

## Claude Code

默认情况下，你可以在所有项目中使用插件。在安装命令后添加 `--scope local`，
即可仅在当前仓库中为自己启用插件。`--scope project` 会写入共享的项目设置。
每位协作者仍需在自己的仓库副本中安装插件。如需固定市场版本，请在来源后加上
`#` 和[发布标签](https://github.com/Muratovnik/assay/releases)，
例如 `Muratovnik/assay#v0.58.0`。参见 [Claude Code 插件指南](https://code.claude.com/docs/en/plugins/install)。

在终端运行以下命令。

```sh
claude plugin marketplace add Muratovnik/assay
claude plugin install assay@assay
```

也可以在 Claude Code 对话中逐条输入以下命令。

```text
/plugin marketplace add Muratovnik/assay
/plugin install assay@assay
```

开启新会话或运行 `/reload-plugins`。打开 `/plugin`，在已安装的插件中查找
**Assay**。插件包含 `evidence-reviewer` 和 `official-docs-researcher`，
前者核查指定材料，后者查阅一手资料。

## Skills CLI

准备好 Node.js 和 `npx`，在项目目录中使用[安装工具](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)
预览可用技能。

```sh
npx skills add Muratovnik/assay --list
```

运行以下命令安装完整集合。按提示选择客户端，确认目标路径。

```sh
npx skills add Muratovnik/assay --skill "*"
```

个人安装请加 `-g`。

### 单个技能

只需安装一个技能即可[试用示例](../../README.zh-CN.md#快速开始)。

```sh
npx skills add Muratovnik/assay --skill test-audit
```

### Google Antigravity

如果项目的 `.agents/skills/` 中已有 Assay，[Antigravity](https://antigravity.google/docs/skills/?tab=ide) 可以直接使用。否则，请在项目根目录运行以下命令。

```sh
npx skills add Muratovnik/assay -a antigravity --skill "*"
```

用 `npx skills list` 检查安装结果。

### Cursor

在项目目录中使用 Node.js 和 `npx` 运行以下命令。个人安装请加 `-g`。

```sh
npx skills add Muratovnik/assay -a cursor --skill "*"
```

用 `npx skills list` 检查项目安装，个人安装则用 `npx skills list -g`。

### OpenCode

在项目目录中使用 Node.js 和 `npx` 运行以下命令。个人安装请加 `-g`。

```sh
npx skills add Muratovnik/assay -a opencode --skill "*"
```

用 `npx skills list` 检查项目安装，个人安装则用 `npx skills list -g`。

### GitHub Copilot

使用 Node.js 和 `npx` 为本机当前用户安装技能。如需在 VS Code 中共享项目技能，
请参见[手动安装](#手动安装)。

```sh
npx skills add Muratovnik/assay -g -a github-copilot --skill "*"
```

运行 `npx skills list -g`，确认 `~/.copilot/skills/` 中有 `test-audit`。
参见[其他客户端和安装路径](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)。

## Gemini CLI

先在 Gemini CLI 中运行 `/skills list`。Gemini、Codex、Cursor、Antigravity
和 OpenCode 可以共用 `.agents/skills/` 中的技能。如果已有 Assay，请跳过安装。

**个人安装** · [内置安装工具](https://geminicli.com/docs/cli/skills/)在 `skills/` 下查找各个技能目录。
如需安装到项目中，请加 `--scope workspace`。

```sh
gemini skills install https://github.com/Muratovnik/assay.git --path skills
```

**当前项目** · 如果已安装 Node.js，也可以直接在项目根目录运行以下命令。

```sh
npx skills add Muratovnik/assay -a gemini-cli --skill "*"
```

任选一种方式安装后，在 Gemini CLI 中运行 `/skills reload` 和 `/skills list`，查找 `test-audit`。

## 导入单个技能

从[发布页](https://github.com/Muratovnik/assay/releases/latest)下载 **Source code (zip)**
并解压。要运行[快速开始示例](../../README.zh-CN.md#快速开始)，请新建 `test-audit` 目录，
从 `skills/test-audit/` 复制以下两个文件，保留 `references/` 子目录。

```text
test-audit/
  SKILL.md
  references/
    discriminating-probes.md
```

这样技能就有了指令和本地示例。依赖其他 Assay 技能的检查仍需单独安装相应技能。

### Gemini Apps

打开 [Gemini 网页版](https://gemini.google.com/)或 Mac 应用，
选择 **Customize → Skills → Create → Upload**。选择准备好的 `test-audit` 目录，
确保 `SKILL.md` 位于根目录。点击 **Upload**，核对名称并点击 **Create**。
在 **Skills** 中确认 `test-audit` 已出现。如需更换参考文件，请[重新上传更新后的目录](https://support.google.com/gemini/answer/17094296?hl=en)。
导入其他技能时，请查看 [Google 的文件和脚本限制](https://support.google.com/gemini/answer/18977944?hl=en)。

### Claude.ai

将准备好的 `test-audit` 目录压缩为 ZIP，确保其中包含 `test-audit/SKILL.md`
和 `test-audit/references/discriminating-probes.md`。
在 [Plugins](https://claude.ai/plugins) 中选择 **Add → Upload plugin**，上传压缩包，
然后在 **Your plugins** 中查找该技能。
[在 Claude 中使用技能需要启用代码执行](https://support.claude.com/en/articles/12512180-use-skills-in-claude)。

## 手动安装

1. 从[发布页](https://github.com/Muratovnik/assay/releases/latest)下载 **Source code (zip)**，
   解压后打开 `skills/`。
2. 将各个技能目录复制到下表中的**一个**项目目录中。保留每个 `SKILL.md` 和配套的
   子目录。可以跳过存放测试用例的 `evals/`。如果目标位置有同名目录，请先停止复制。
3. 重新打开项目，在技能列表中查找 `test-audit`。

| 客户端 | 项目中的目标目录 |
| --- | --- |
| [Codex](https://developers.openai.com/codex/skills/)、Gemini CLI、Google Antigravity、Cursor、[OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills/` |
| VS Code 中的 GitHub Copilot | `.github/skills/` |
| Claude Code | `.claude/skills/` |

例如，Codex 项目中应有以下文件。

```text
.agents/skills/test-audit/SKILL.md
```

在 VS Code 中选中目标智能体，通过命令面板运行 **Chat: Open Customizations**，
然后选择 **Skills**。如果没有看到技能，请[核对该智能体的技能目录](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference)。

## 验证安装

将新会话中的技能列表与[目录](../../skills/README.md)对照。如果一个名称出现两次，
请用原来的安装工具移除多余副本。运行[测试示例](../../README.zh-CN.md#快速开始)
可以检查显式调用。自动选择技能的行为需要另行验证。

**仅适用于插件。** 在插件或相同版本的 Assay 仓库根目录运行 `python -I -B hooks/runtime/cli.py doctor --client codex`，
或将 `codex` 换成 `claude`。该命令显示可读取的配置。请在客户端确认信任设置和实际执行情况。

## 自动技能提醒

完整插件为 Claude Code 和 Codex 分别提供 [`hooks/hooks.json`](../../hooks/hooks.json)
和 [`hooks/codex.json`](../../hooks/codex.json)。`UserPromptSubmit` 提醒智能体
为任何语言的请求选择合适的技能。会话和委派提醒不授予修改或委派权限。

识别显式技能选择还需要在钩子使用的解释器隔离环境中安装 `hooks/requirements.txt`
列出的依赖。提醒和子智能体启动检查无需 Markdown 解析器。钩子不会自行安装依赖、
调用模型或访问网络。


Claude Code 和 Codex 的来源检查会暂缓每轮首次向用户提问。对于每个选项，
如果一两次查阅或工具调用就能查明决定该选项是否适用的事实，智能体应先核实，
再更新所有依赖该事实的选项。如果事实仍不明确，应说明选项适用的条件。
同一轮中再次调用即可通过。只向其他会话提问不会触发这项检查。
在 `disabled_rules` 中添加 `question-sources` 可关闭此检查。
详见[提问前的来源检查](../how-to/hooks.md#question-source-check-in-claude-code-and-codex)。

更新后通过客户端界面检查插件启用和 hooks 信任。技能 CLI 与 `install-links`
不安装 hooks，也不修改个人 AGENTS.md。

详见[配置、doctor、客户端限制及离线 replay](../how-to/hooks.md)。该指南区分文件存在、
配置和运行观察，说明可选状态、回滚、重复 hooks 与 custom effort 限制。

## 符号链接安装器

需要 Git、Python 3.11+ 和长期保留的本地仓库。如果已有本地仓库，请在其根目录
仅运行下面代码块的最后一行。

```sh
git clone https://github.com/Muratovnik/assay.git
cd assay
python -m venv .cache/assay-tools
```

在同一终端激活环境。macOS/Linux 使用 `. .cache/assay-tools/bin/activate`，
PowerShell 使用 `.\.cache\assay-tools\Scripts\Activate.ps1`。

```sh
python -m pip install -r requirements-tools.txt
```

**如果已安装 Codex 插件**，请仅预览两个智能体配置，避免重复安装技能。
Claude Code 插件已包含两个配置。

```sh
python tools/assay.py plan --client codex --kind profile
```

`FOREIGN` 表示现有文件与即将写入的内容不同。请先停止并[检查现有配置](how-to/upgrade-linked-install.md)。
确认路径无误且没有冲突后，仅安装配置。

```sh
python tools/assay.py install-links --client codex --kind profile
```

**如果两个插件都没有安装**，请预览两个客户端的技能和配置。

```sh
python tools/assay.py plan
```

如果出现 `FOREIGN`，请保留现有文件并先阅读[升级指南](how-to/upgrade-linked-install.md)。
确认路径无误后再应用计划。

```sh
python tools/assay.py install-links
```

`plan` 不写入任何内容。它会逐个打印将要创建的目标，以及每个目标对应的精确回滚
目标；`--json` 以结构化形式输出同样的内容，`--home` 则把整个计划指向一个隔离
目录，用于试运行。

随后 `install-links` 会创建：

```text
~/.agents/skills/<名称>   -> <检出目录>/skills/<名称>
~/.claude/skills/<名称>   -> ~/.agents/skills/<名称>
~/.codex/agents/<配置>.toml   由 profiles/<配置>.json 渲染
~/.claude/agents/<配置>.md    由 profiles/<配置>.json 渲染
```

它会先对整个计划做预检。真实目录、外来链接、被修改过的适配器，或作为重解析点的
上级目录，都会在第一次写入之前中止本次运行。

**在 Windows 上**，创建目录符号链接需要相应权限，通常是开发者模式或提升权限的
终端。缺少该权限时安装器直接失败，不会退回到调用 shell。

如果 Claude Code 已安装插件，插件本身就提供这些技能和两个配置，Claude 条目会让每个
技能出现两次。给 `plan`、`install-links` 和 `uninstall-links` 加上
`--client codex` 只处理 Codex 条目，加上 `--client claude` 则只处理 Claude 条目。
Claude 的技能链接经由 Codex 链接解析，因此单独安装 Claude 需要 Codex 链接已就位；
只要 Claude 链接仍在，单独移除 Codex 就会被拒绝。要从现有安装中去掉 Claude 条目，
运行 `python tools/assay.py uninstall-links --client claude`。

`--kind profile` 或 `--kind skill` 会把这三个命令限定为一种资源。已安装 Codex
插件时，请使用 `--client codex --kind profile`：技能由插件提供，只有配置需要
安装器。要把现有的 Codex 链接安装迁移到插件，请用
`python tools/assay.py uninstall-links --client codex --kind skill` 移除技能链接并
保留配置。

## 子智能体的模型选择

客户端配置（架构版本 5）中的 `routes` 表为各类任务指定模型和推理强度。
`route-candidates` 根据缓存的基准数据推荐组合。参见[路由表](../../skills/route-subagents/references/route-table.md)。
钩子通过 `ASSAY_ROUTING_CONFIG` 或插件的 `routing.json` 找到配置。旧版安装需要
[从 0.28 升级](../../skills/route-subagents/references/route-table.md#upgrade-from-028)。
请在每个客户端的新会话中确认一次不符合配置的启动会被拒绝。客户端可能静默跳过不受信任的钩子。

## 卸载

请使用原来的安装方式和作用范围。

- **Codex** · 运行 `codex plugin remove assay@assay` 或在 `/plugins` 中移除。
- **Claude Code** · `claude plugin uninstall assay@assay`。
- **Skills CLI** · `npx skills remove Muratovnik/assay`。个人安装请加 `-g`。
- **Gemini CLI** · `gemini skills uninstall test-audit` 移除一个技能。
  在原作用范围内按名称逐个移除其余技能。
- **手动复制** · 只移除当初复制的目录。
- **符号链接** · 在原版本的仓库中运行以下命令，保留安装时的 `--client`
  和 `--kind` 选项。

```text
python tools/assay.py uninstall-links
```

只有链接目标或渲染字节仍与当前计划完全一致的条目才会被移除。你手工改动过的内容
会被保留并在输出中列出：卸载不会悄悄丢弃你的修改。

## 升级

在 **Codex** 中运行 `codex plugin marketplace upgrade assay` 刷新市场。
打开 `/plugins` 应用可用更新，重启 Codex 后重新检查钩子信任设置。
使用 **Skills CLI** 时，运行 `npx skills update test-audit`，指定已安装的技能名称和原作用范围。
对于 **Gemini CLI** 或**手动复制**的技能，先备份本地改动，再移除旧副本并重新安装。

如果当前 Codex 会话仍指向已删除的版本，请在更新后的仓库中运行
`python -B tools/check_codex_hooks.py --cwd <项目> --skill-path code-change`。
请替换技能名称，并用 `--codex` 指定目标可执行文件。命令会输出客户端报告的受信任钩子所属插件中的技能路径。
重新阅读该文件并以它为基准打开引用文件。若失败，请重启客户端并检查信任设置。不要按缓存中的最高版本号选择。

通过 Claude Code 插件安装时，先刷新 marketplace 的列表，再更新插件。新版本会在下一个会话中加载，
在已运行的会话中则执行 `/reload-plugins` 后加载。

更新前，请私下备份 `~/.claude/plugins/installed_plugins.json`（如已自定义 Claude 目录，请使用该目录）。
更新后立即在 Assay 仓库中运行 `python -B tools/check_claude_update.py <备份> <当前文件>`。
此命令会比较版本 2 注册表中除 `assay@assay` 以外的内容。如果发现变化（退出码 1）或无法检查（退出码 2），
请停下并保留两个文件。恢复前，请检查是否有其他插件同时更新。

```text
claude plugin marketplace update assay
claude plugin update assay@assay
```

克隆或刷新 marketplace 默认限时 120 秒。如果在大型仓库或慢速连接上失败，例如出现
`Git clone timed out after 120s`，请将 `CLAUDE_CODE_PLUGIN_GIT_TIMEOUT_MS` 设为更长的时限（单位为毫秒，
例如 `300000`），然后在同一个 shell 中重试（已于 2026-11-05 对照
[Claude Code 插件故障排除文档](https://code.claude.com/docs/en/plugins/troubleshooting#git-clone-timed-out-after-120s)核实）。

使用符号链接安装器时，拉取新版本后重新运行安装器，每一步都保持相同的 `--client` 和 `--kind` 选择。如果两个版本之间
配置适配器发生了变化，升级需要按
以下顺序分两步进行：

```text
# 在创建了当前适配器的那个版本上执行
python tools/assay.py uninstall-links
# 然后在新版本上执行
python tools/assay.py install-links
```

这一点很重要，因为卸载只会移除它能识别的字节。适配器变化之后再从新版本执行卸载，
旧的适配器会留在原处，只能手工清理。

在执行上述任一步骤之前，请把现有适配器字节与链接目标复制一份到受管目录之外。
那份外部快照才是回滚依据；安装目录旁边的状态文件不是。

同一次升级的逐步操作，包括事先要保存什么、出问题后如何回退，见
[升级符号链接安装](how-to/upgrade-linked-install.md)。
