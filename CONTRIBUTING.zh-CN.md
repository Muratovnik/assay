# 参与贡献

[English](CONTRIBUTING.md) · [Русский](CONTRIBUTING.ru.md) · **简体中文**

英文版本为准。命令输出、规则名称与配置键不作翻译。

感谢你来看。这是一个人维护的一组方法，之所以公开，是因为它们或许对你的智能体也
有用。欢迎提交 issue 与 pull request；回复以尽力而为为准，不保证当天回复。

## 动手之前

**新增技能请先开 issue。**门槛是「有一个以上已证实的使用方的能力」；在动手前听到
「这个方法已被现有技能覆盖」，比在评审时才发现要省事得多。把两个技能合并为一个，
在这里是正常结果。

**小修不必讲究流程。**指令写错、链接失效、描述在不该触发的任务上触发——直接提交
pull request。

## 环境准备

```text
git clone https://github.com/Muratovnik/assay.git
cd assay
python -m pip install -r requirements-tools.txt
```

请使用隔离环境。本仓库中的任何东西都不会装进全局环境，也不应该开始这么做。

## 校验

提交改动前先跑一遍，需要几分钟。

```text
python -B tools/check.py --all
```

这条命令运行全部校验，每项一结束就输出其结果（测试集还会给出运行的测试数），不会在第一个失败处停下。`make check` 是同一条
命令，并会创建审计材料包测试集所需的临时目录，因此无需事先准备任何东西。

要单独运行某一项校验，清单在 `tools/check.py` 中。持续集成在 Linux 与 Windows 上
运行 `check --all`，随后运行带历史检查的发布审计，并在 Linux 上用
`claude plugin validate .` 校验 Claude 插件清单。

校验**不会**检查哪些方面，写在 [AGENTS.md](AGENTS.md)（英文）里；在信任一次绿色
运行之前，请先读它。

## 推送到 `main`

本节面向维护者。用户直接从 `main` 安装 Assay，因此一个提交只有在 GitHub 于 Linux 和
Windows 上检查过同一个提交之后，才能进入 `main`。先把它推送到 `candidate` 分支，等待约
五分钟让检查完成，再推送到 `main`：

```text
git push --force origin HEAD:candidate
gh run list --workflow check.yml --branch candidate --limit 1
gh run watch RUN_ID --exit-status
git push origin HEAD:main
git push origin --delete candidate
```

`RUN_ID` 是 `gh run list` 输出的编号。请确认该运行对应你的提交：运行会在推送几秒后出现。
必须通过的检查是 `check (ubuntu-latest)` 和 `check (windows-latest)`。

- 检查结果属于提交本身。执行 amend、rebase 或合并之后，请把新的提交再次推送到
  `candidate`。推送到 `main` 不会再次触发运行。
- `candidate` 只有一个，新的推送会取消之前的运行。如果其他人的检查仍在进行，请等它结束。
- 检查失败时 `main` 保持不变。修正提交后再次推送到 `candidate`。
- 发布提交在打标签之前也走同样的流程。
- 要接受 pull request，请在本地合并，并用同样的方式检查合并提交。合并按钮生成的提交
  没有自己的检查结果。

## 如何新增技能

1. 创建 `skills/<name>/SKILL.md`，在 frontmatter 中写明 `name`（与目录同名）、
   `description` 与 `license: MIT`。
2. `description` 要成对地写：何时使用该方法，以及何时跳过它。后半句才是让它不在
   无关工作上触发的关键。
3. 保持 `SKILL.md` 简短。有条件才需要的深度放进 `references/`，仅在任务需要时
   加载。
4. 添加 `agents/openai.yaml`，其中的 Codex 界面字符串使用英文。
5. 添加 `evals/`，包含用例与单独的评分标准。输入与评分标准分开存放，并且在技能
   执行用户任务期间都不会被读取。
6. 在 `catalog.toml` 中登记该资产，在 `hooks/activation-rules.toml` 中为它写一条提示，
   在 `tools/assay.py` 的 `CUE_TERMS` 中为它加一项（提示与描述的 `Use when` 子句——
   没有该子句时为首句——都必须包含的词干），在 `README.md`、`README.ru.md` 与
   `README.zh-CN.md` 的技能表中各加一行，把它列入
   `tools/compatibility_fixture.py` 与 `tools/test_assay.py` 的手工清单；若有成对的
   评估数据，再列入 `tools/eval_assets.py` 的 `PAIRED_SKILLS`。然后运行
   `python -B tools/catalog_docs.py --write` 与 `python -B tools/assay.py render`，
   刷新生成的清单、客户端清单与技能索引。校验会比对这些字节，漏掉 render 会让
   构建失败。

技能如果需要脚本，脚本放在该技能目录内，并带上自己的依赖文件。它们接受显式路径，
绝不写死你本机的路径，并在退出码中区分成功、被证否的条件与证据缺失。

## 提交信息

采用 Conventional Commits，类型限定为 `build`、`chore`、`ci`、`docs`、`feat`、
`fix`、`perf`、`refactor`、`revert`、`style`、`test`。scope 可选且小写；`!` 表示
破坏性变更。

写清楚改了什么，以及为什么值得改。只复述 diff 的提交信息，会让读者花掉你省下的
那些时间。

`CHANGELOG.md` 遵循 Conventional Commits 的 Angular 预设：`feat` 与 `fix` 的标题
成为条目，可选的 scope 成为加粗前缀，`BREAKING CHANGE` 脚注自成一节。你的标题就是
条目，所以请为读发布说明的人写，而不是为读 diff 的人写。

**不要在提交、pull request、发布说明或受版本管理的文件中，把 AI 工具列为作者、
共同作者、评审者或生成者。**请使用你自己的身份。

## 如何报告问题

一份好的技能问题报告会说明：你提了什么要求、哪个技能启用了或本该启用却没有，以及
它产出了什么。请附上客户端及其版本：各客户端的启用行为并不相同，在某一个客户端上
触发错位的方法，在另一个上可能是正确的。

任何与安全相关的问题，请通过 [SECURITY.zh-CN.md](SECURITY.zh-CN.md) 反馈，而不要
公开提交 issue。
