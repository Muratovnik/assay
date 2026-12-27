# Как устроен assay

Маршрут по умолчанию — таблица владельца в конфигурации маршрутизации клиента:
несколько классов задач, у каждого модель и effort для его субагентов. Основной
агент выбирает класс, а хук отклоняет запуск Claude или
Codex без пары объявленного класса или с парой, которую заменило бы наследование
или переменная окружения. Без таблицы запуск Claude по-прежнему обязан назвать обе
настройки. Команда `route-candidates` предлагает пары по кэшу бенчмарков; таблицу
утверждает владелец. Подробности: [таблица маршрутов](../../skills/route-subagents/references/route-table.md).

С привязкой маршрутизации плагина обработка событий хука записывает, во что хост
превратил запрошенные алиас и effort запуска Claude. Клиент отвечает за полномочия,
запуск и фактическую квоту; Assay — за контракты, локальные метаданные и
диагностический replay. Новый daemon или обязательные платные прогоны не нужны.
Советчика маршрутизации, режима `required` и телеметрии исполнения из прежних
выпусков больше нет: [переход с 0.28](../../skills/route-subagents/references/route-table.md#upgrade-from-028).

[English](../architecture.md) · **Русский** · [简体中文](../zh-CN/architecture.md)

Английская версия канонична. Вывод команд, имена правил и ключи конфигурации не
переводятся.

Каждый навык — это каталог в `skills/`, каждый профиль агента — файл JSON в
`profiles/`, а `catalog.toml` — полная опись. Ничего не дублируется под клиента:
установщик линкует или рендерит единственный источник в тот каталог, который
читает конкретный клиент.

## Опись

Заголовки колонок в таблице ниже не переводятся: блок генерируется из
`catalog.toml` и сверяется гейтом во всех трёх языковых версиях.

<!-- assay:catalog:start -->

<!-- Generated from catalog.toml by tools/catalog_docs.py; do not edit this block. -->
| Asset | Activation | Codex target | Claude target |
| --- | --- | --- | --- |
| `skill/route-subagents` | automatic | `~/.agents/skills/route-subagents` | `~/.claude/skills/route-subagents` |
| `skill/ui-delivery` | automatic | `~/.agents/skills/ui-delivery` | `~/.claude/skills/ui-delivery` |
| `skill/product-flow-mapping` | automatic | `~/.agents/skills/product-flow-mapping` | `~/.claude/skills/product-flow-mapping` |
| `skill/independent-audit` | automatic | `~/.agents/skills/independent-audit` | `~/.claude/skills/independent-audit` |
| `skill/skill-evaluation` | automatic | `~/.agents/skills/skill-evaluation` | `~/.claude/skills/skill-evaluation` |
| `skill/evidence-research` | automatic | `~/.agents/skills/evidence-research` | `~/.claude/skills/evidence-research` |
| `skill/research-driven-change` | automatic | `~/.agents/skills/research-driven-change` | `~/.claude/skills/research-driven-change` |
| `skill/test-writing` | automatic | `~/.agents/skills/test-writing` | `~/.claude/skills/test-writing` |
| `skill/test-audit` | automatic | `~/.agents/skills/test-audit` | `~/.claude/skills/test-audit` |
| `skill/software-architecture` | automatic | `~/.agents/skills/software-architecture` | `~/.claude/skills/software-architecture` |
| `skill/code-change` | automatic | `~/.agents/skills/code-change` | `~/.claude/skills/code-change` |
| `skill/implementation-planning` | automatic | `~/.agents/skills/implementation-planning` | `~/.claude/skills/implementation-planning` |
| `skill/technical-writing` | automatic | `~/.agents/skills/technical-writing` | `~/.claude/skills/technical-writing` |
| `skill/text-writing` | automatic | `~/.agents/skills/text-writing` | `~/.claude/skills/text-writing` |
| `skill/audience-research` | automatic | `~/.agents/skills/audience-research` | `~/.claude/skills/audience-research` |
| `skill/content-strategy` | automatic | `~/.agents/skills/content-strategy` | `~/.claude/skills/content-strategy` |
| `skill/distribution-planning` | automatic | `~/.agents/skills/distribution-planning` | `~/.claude/skills/distribution-planning` |
| `skill/community-engagement` | automatic | `~/.agents/skills/community-engagement` | `~/.claude/skills/community-engagement` |
| `skill/product-adoption` | automatic | `~/.agents/skills/product-adoption` | `~/.claude/skills/product-adoption` |
| `skill/impact-analysis` | automatic | `~/.agents/skills/impact-analysis` | `~/.claude/skills/impact-analysis` |
| `skill/retrospective` | automatic | `~/.agents/skills/retrospective` | `~/.claude/skills/retrospective` |
| `skill/critical-discussion` | automatic | `~/.agents/skills/critical-discussion` | `~/.claude/skills/critical-discussion` |
| `skill/instruction-maintenance` | automatic | `~/.agents/skills/instruction-maintenance` | `~/.claude/skills/instruction-maintenance` |
| `profile/evidence-reviewer` | explicit | `~/.codex/agents/evidence-reviewer.toml` | `~/.claude/agents/evidence-reviewer.md` |
| `profile/official-docs-researcher` | explicit | `~/.codex/agents/official-docs-researcher.toml` | `~/.claude/agents/official-docs-researcher.md` |

<!-- assay:catalog:end -->

`catalog.toml` хранит владение, способ активации и точные цели установки. В нём
нет ни модели, ни уровня усилий, ни состояния времени выполнения, ни манифеста
пакета, ни путей с конкретной машины. `VERSION` помечает контракт исходников;
установщик и клиентские манифесты читают его, а не повторяют.

## Топология обнаружения

Навык ставится один раз, а доступен дважды. Native-каталог навыков хранит ссылку
на каталогизированный источник, а Claude линкуется на эту же запись, а не на
вторую копию:

```text
~/.agents/skills/<name> -> <checkout>/skills/<name>
~/.claude/skills/<name> -> ~/.agents/skills/<name>
```

Проекции в `~/.codex/skills` нет. Codex читает `.agents/skills` в проекте и
`~/.agents/skills` для учётной записи, а его каталог `.system` принадлежит
клиенту. Профилям агентов нужны разные форматы файлов под каждого клиента,
поэтому они рендерятся, а не линкуются; их цели — в описи выше.

Этот раздел говорит, как устроена раскладка.
[Почему один источник доходит до разных клиентов](explanation/discovery-topology.md)
объясняет, почему она такая — `~/.agents/skills` читает не один клиент, это не
чья-то личная папка — и чего стоит каждое решение.

Автоматическое срабатывание навыка не даёт права делегировать или что-либо
менять. Делегирование — на один уровень: порождает исполнителей только основной
агент, а исполнитель не создаёт следующего. Эта политика принадлежит
`route-subagents` и в других навыках не повторяется.

Профили — границы возможностей, а не роли с закреплённой моделью. Адаптер Codex
выключает shell и приложения и не просит песочницу: Codex сохраняет песочницу и
политику подтверждений родительской сессии, что бы ни просил файл агента, поэтому
проекция говорит, что её граница «только чтение» держится на инструкциях и
выключенном shell. Адаптер Claude несёт список инструментов, выведенный из
возможностей. Исполняемый доказательный инструмент заявляет только
`evidence-reviewer`, и ни одна проекция его не запускает: в Codex там нет shell,
а Claude игнорирует режим разрешений subagent из плагина, поэтому обе называют
инструмент недоступным и вместо запуска читают квитанции вызывающего. Проверяйте
действующую политику сессии, а не исходите из того, что родительский процесс
оставил её только на чтение.

## Защищённый жизненный цикл

`python tools/assay.py plan` ничего не пишет. Для каждой каталогизированной цели
он сообщает ожидаемую цель ссылки или хеш адаптера, текущее состояние и точную
цель отката. `install-links` проверяет весь план заранее и принимает только
отсутствующую цель либо в точности ту же проекцию: реальный каталог, чужая
ссылка, изменённый адаптер или родитель, являющийся точкой повторного разбора,
останавливают весь запуск до первой записи.

Создание идемпотентно. Если запись сорвалась, удаляются только записи, созданные
этим запуском, и только после повторной проверки их идентичности.
`uninstall-links` проверяет так же и удаляет только точные ссылки или байты
адаптера: отсутствующая цель безвредна, а расхождение сохраняется и попадает в
отчёт, а не перезаписывается.

В Windows используется системный API симлинков на каталог, и при отсутствии
права установщик отказывается работать. Отката к оболочке, в которой путь мог бы
быть истолкован как синтаксис, здесь нет.

У жизненного цикла нет ни архива, ни хеша пакета, ни базы состояния установки,
ни блокировки, ни журнала. Его основание — текущий каталог и ревизия исходников;
поэтому адаптер, поставленный старой ревизией, должен быть снят ею же, прежде
чем новая поставит свой.

## Обновление и откат

Обновление задействует две ревизии: запустите `uninstall-links` из той ревизии,
которая создала текущие адаптеры, а затем `install-links` из новой. Перед живой
установкой или удалением сохраните затронутые байты источника и наблюдаемый
вектор целей вне управляемых каталогов, включая уже имеющиеся расхождения, и
держите этот снимок, пока оба клиента не будут опробованы.

Откат восстанавливает ровно записанные цели из этого снимка. Он никогда не
смешивает старый источник с новой регистрацией и сохраняет постороннее
расхождение, вместо того чтобы сровнять его ради прохождения предварительной
проверки. Файл состояния рядом с установкой её резервной копией не является.

[Обновление symlink-установки](how-to/upgrade-linked-install.md) — та же
последовательность как процедура, где снимок делается первым шагом, а
восстановление — последним.

## Гейты

```text
python -B tools/check.py --all
```

Одна команда прогоняет все гейты и сообщает о каждом, а не останавливается на
первом упавшем: проверка исходников, модульный набор `tools/`, фикстура
совместимости, сгенерированный документ описи, данные оценки, отрендеренные
клиентские файлы, набор аудит-пакетов и фикстуры сохранности. `make check` — та
же команда, и она создаёт рабочий каталог, нужный набору аудит-пакетов. Чтобы
запустить один гейт, список лежит в `tools/check.py`.

Они доказывают структуру исходников, детерминированность плана, семантику
защищённой установки и удаления и возможности адаптеров. Они не могут доказать,
что клиент обнаружил навык или что песочница действительно действовала: для
этого нужен прогон в свежем клиенте, а что именно такой прогон устанавливает, а
что нет, сказано в [заметке об оценках](evaluation.md).
