# 评测能证明什么

[English](../evaluation.md) · [Русский](../ru/evaluation.md) · **简体中文**

英文版本为准。命令输出、规则名称与配置键不作翻译。

每个技能的 `evals/` 目录都说明了要测试什么。
[0.51.1 版本说明](../../CHANGELOG.md#0511-2026-11-26)记录了一次实际的版本对比。

使用新版 `instruction-maintenance` 时，智能体在 9 次运行中有 6 次查阅了参考文档或
执行了文本保留检查。在使用旧版的 9 次运行和 6 次对照运行中，智能体都没有采取
这两项操作。两个版本每次都保留了指令的原意。
这次对比显示智能体的工作方式发生了变化，但没有显示它在保留原意方面有所改善。

同一版本的另一次对比则显示结果本身也有差别。在 `test-writing` 中加入一句话后，
智能体编写的测试能够发现错误提示缺少 `alert` 角色。
[任务、评分方式和局限](../test-writing-comparison.md)见英文页面。

## 评测目录里有什么

评测数据是把输入与评分标准分开存放的：`cases.json`（或另行命名的用例集合）保存
任务提示及其上下文，`rubric.json` 保存一个好的回答必须包含与不得包含的内容。部分
技能还有 `trigger-cases.json`，用于「这个技能是否应当启用」这个单独的问题；
`evaluation.md` 则说明一次运行如何设置。

`independent-audit` 把用例放在自己的夹具布局中，而不是成对的 JSON 文件里。
`skill-evaluation` 现在有成对的决策用例与发现用例、单独的仅供评测者使用的元数据
和运行协议。它的人工 `research-and-transfer.md` 规格仍然保留，用于有来源依据的迁移
场景；这些规格不是已执行的结果。
工作流用例涵盖 CSV 分析、错字修复、身份验证修改、报告生成和只读验证。
用例集合文件定义任务与协议，并不是已完成执行的记录。

它们是评测数据，不是运行时指令。技能自身的文本也这样写明：在执行用户任务时，技能
不得读取自己的用例与评分标准。读评分标准，正是一个方法开始拿高分却并没有变好的
方式。

## 校验检查了什么

`python tools/eval_assets.py check` 校验主输入/评分标准文件对与辅助文件对，包括
`ui-delivery`：用例 ID、评分标准引用、允许的字段和可移植的内联输入路径。
`independent-audit` 的夹具路径由现有的文件型用例协议校验。

带标签的触发用例单独校验。`skills/ui-delivery/evals/trigger-cases.json` 要求唯一的 ID、非空的
提示与理由，以及布尔标签。旧式 `skills/independent-audit/evals/trigger-evals.json` 保留没有 ID
的 prompt/boolean 记录，并声明执行状态。这些标签属于评测者数据；通用 `prepare`
在分配执行者材料包之前拒绝它们。校验不执行夹具，也不运行模型。

工具测试集确实会执行，且都不运行模型。审计材料包测试集
（`skills/independent-audit/evals/test_prepare_case.py`）构建只含输入的冻结材料包，
并验证准备过程排除了评分标准、其他用例与既往回答，且材料包清单的摘要与实际写入的
内容一致。技能快照在单技能和组合材料包中保留 `SKILL.md`、可选的
`agents/openai.yaml` 适配器，以及 `references`、`assets`、`scripts`、`templates` 和
`examples` 中资源的原始字节。`evals` 等评测者存储不在资源允许列表内。
链接资源和特殊文件在分配材料包之前被拒绝。
从检出目录生成的快照只包含 Git 跟踪或未忽略的文件；冻结副本则按其现有内容原样采用。
保全性测试集（`skills/technical-writing/evals/test_text_check.py`）以夹具
文件对运行该技能随附的 `text_check.py`，并按其文档约定核对：每种模式比较哪些区域、
每种结果给出哪个退出码，以及该检查不会改动两个输入文件。

`tools/test_eval_assets.py` 还会检查内联材料包的准备与元数据校验，包括拒绝无效输入
以及排除评测者答案键。这些检查确立的是结构一致性，以及测试所断言的具体工具行为；
它们不能确立用例的语义独立性、评分预期的正确性、实际生效的访问隔离或回答质量。

## 有意不去证明的事

持续集成中不运行任何模型。本仓库没有评分、没有排行榜，也不声称某个技能能把结果
提升多少个百分点。要测量那些，需要针对冻结基线、经授权的可比运行，而结果只属于测量当时的
客户端、模型与日期，而不属于技能本身。

静态文件同样无法证明「已被发现」。技能被装到客户端文档所述的技能根目录，并不证明
客户端加载了它；模型声称自己用了某个技能，也不是它确实用了的证据。
`tools/native_smoke.py` 正是为这个缺口而存在：它检查一次已记录的客户端运行，报告
加载器事件是否真的发生过。它的结论有意收窄，对 Codex 则返回 `unverified`，因为从
它的事件到技能启用之间不存在够格的映射。

对沙箱也要同样谨慎。智能体配置运行在客户端为会话提供的沙箱中，在 Codex 上即父会话的
沙箱，无论适配器怎么写；会话是否保持只读，是那次运行的属性，而不是文件的属性。请核实实际生效的策略，而不是读适配器了事。

## 如果你想自己评测某个技能

使用冻结材料包的准备工具，让被测方法只看到输入：

```text
python tools/eval_assets.py prepare --cases skills/<skill>/evals/cases.json --case <id> --output-parent <your evidence directory>
```

把返回的清单摘要保存到材料包之外，然后在运行前后用
`skills/independent-audit/evals/verify_packet.py` 校验该材料包。把一个方法与基线
比较，意味着使用基线自身版本中的冻结目录，而不是今天这份技能副本。

## 小规模配对比较

方法修改的初步比较使用现有[配对流程](../../skills/skill-evaluation/references/paired-pilot.md)。
分别观察加载、决策、合法行为是否保留以及总成本。小规模诊断不等于整个技能库的
评分，也不能证明普遍节省。

## 仅供评测者使用的用例元数据

可选的 `case-metadata.json` 位于 `cases.json` 旁；辅助集合 `<prefix>-cases.json`
对应 `<prefix>-case-metadata.json`。没有元数据的现有文件对仍受支持。元数据包含
`schema_version: 1`、相同的 `skill_name`，以及与其输入文件完全相同的用例集合和
用例 ID。每条记录都包含以下字段，均为非空且无首尾空白的字符串：

| 字段 | 含义 |
| --- | --- |
| `id` | 所在集合中匹配的用例 ID。 |
| `group` | 共享同一事件、模板、项目或预期答案的用例；无关用例使用不同的组。 |
| `purpose` | `routine`、`regression`、`challenge` 或 `should-not-fire`。 |
| `source` | 来源，包括该用例是否为合成用例。 |
| `rationale` | 该用例为何属于目标任务总体。 |
| `split` | `working`、`selection` 或 `final`。 |
| `exposure` | `public`、`development` 或 `sealed`。 |

校验器拒绝未知或缺失的字段、无效的分类、不匹配的 ID、没有对应集合的元数据文件，
以及在同一技能的主集合与辅助集合中跨越不同划分的已声明组。最终用例必须声明为
`sealed`。这种声明并不能证明访问受限：公开文件不会因为改了标签就变成秘密。因此仓库
校验只接受 `public` 记录；其他暴露值和 `final` 角色用于保存在仓库之外的评测者侧
用例集合。校验器无法发现未声明的语义关联，也无法验证代表性。随附的所有
`skill-evaluation` 用例都明确是公开的工作材料，而不是私有的最终测试集。

`prepare` 不加载也不复制元数据文件或评分标准，输入一侧仍然只接受 `id`、`prompt`、
`context` 和 `files`。这只是打包边界，并不保证执行者无法从别处访问原始仓库。源摘要
标识的是输入，而不是测量版本：请把评分标准、评判配置、元数据以及划分与暴露历史
另行保存在协调者现有的证据记录中。

从实际使用中记录的案例不是评测数据。案例只能在
脱敏后手动进入 `evals/` 用例集合，`purpose` 设为 `regression` 或 `should-not-fire`，
`source` 指明已复查的记录；任何记录都不会自动变成评测用例、规则或方法改动。

## 从配对试验到迭代改进

新建或实质修改用例集合或评测者时，使用
[评测设计](../../skills/skill-evaluation/references/eval-design.md)。当请求需要多个
候选修改时，使用
[有界迭代改进](../../skills/skill-evaluation/references/iterative-improvement.md)。
两者都不新增运行器、模型评测活动或发布结果的要求。
