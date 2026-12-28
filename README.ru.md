<div align="center">

<img src="docs/images/assay-mark.svg" width="72" height="72" alt="">

# Assay

Навыки для ИИ-агентов в разработке ПО. В основе — исследования и A/B-тесты.

[English](README.md) · **Русский** · [简体中文](README.zh-CN.md)

[![checks](https://img.shields.io/github/check-runs/Muratovnik/assay/main?label=checks&style=flat-square)](https://github.com/Muratovnik/assay/actions/workflows/check.yml)
[![release](https://img.shields.io/github/v/release/Muratovnik/assay?style=flat-square)](https://github.com/Muratovnik/assay/releases)
[![license](https://img.shields.io/github/license/Muratovnik/assay?style=flat-square)](LICENSE)

![В срезе тёмной породы видна золотая жила.](docs/images/assay-hero.webp)

[Установка](#установка) · [Первый запуск](#первый-запуск) · [Все навыки](skills/README.md)

</div>

## Возможности

Покупатель дважды нажал «Оплатить» и получил два заказа. Вот как разобрать этот случай с агентом.

- [Проследить путь заказа](skills/product-flow-mapping/SKILL.md) от первого нажатия до повторного запроса.
- [Проверить идею](skills/critical-discussion/SKILL.md). Поможет ли блокировка кнопки, если после тайм-аута запрос повторится автоматически?
- [Написать тест](skills/test-writing/SKILL.md), который упадёт, если повторный запрос создаст ещё один заказ.
- [Проверить исправление](skills/independent-audit/SKILL.md) на случай, когда первый запрос прошёл, а ответ потерялся.

<details>
<summary><strong>Выбрать навык по задаче</strong></summary>

| Навык | Пример запроса |
| --- | --- |
| [critical-discussion](skills/critical-discussion/SKILL.md) | Стоит ли добавлять кеш, если почти все запросы уникальны? |
| [evidence-research](skills/evidence-research/SKILL.md) | По истории версий и коду выясни, когда этот параметр включили по умолчанию. |
| [research-driven-change](skills/research-driven-change/SKILL.md) | Сравни поддерживаемые замены библиотеки и составь план перехода. |
| [product-flow-mapping](skills/product-flow-mapping/SKILL.md) | Покажи, что видит покупатель при сбое оплаты и повторной попытке. |
| [software-architecture](skills/software-architecture/SKILL.md) | Где хранить общее правило расчёта цены для покупок и возвратов? |
| [implementation-planning](skills/implementation-planning/SKILL.md) | Спланируй изменение схемы, совместимое со старыми и новыми клиентами. |
| [code-change](skills/code-change/SKILL.md) | При повторном запросе используй номер исходного заказа. |
| [ui-delivery](skills/ui-delivery/SKILL.md) | Сохрани введённый адрес на экране, если отправка формы не удалась. |
| [test-writing](skills/test-writing/SKILL.md) | Напиши тест, который обнаружит повторное создание заказа. |
| [test-audit](skills/test-audit/SKILL.md) | Какие ошибки в расчёте доставки пропустят эти тесты? |
| [independent-audit](skills/independent-audit/SKILL.md) | Сверь патч с требованиями и перечисли расхождения без правок. |
| [technical-writing](skills/technical-writing/SKILL.md) | Перепиши инструкцию по установке для нового пользователя. |
| [text-writing](skills/text-writing/SKILL.md) | Объясни покупателю, как мы вернули повторно списанную сумму. |
| [audience-research](skills/audience-research/SKILL.md) | Выясни, кому трудно сверять счета и как эти люди сейчас выходят из положения. |
| [content-strategy](skills/content-strategy/SKILL.md) | Какие вопросы читателей заслуживают отдельной статьи, а на какие лучше ответить в руководстве? |
| [distribution-planning](skills/distribution-planning/SKILL.md) | Где стоит рассказать об инструменте, что показать и когда лучше отложить публикацию? |
| [community-engagement](skills/community-engagement/SKILL.md) | Читатель воспроизвёл ошибку. Подготовь ответ и предложи, как проверить исправление вместе с ним. |
| [product-adoption](skills/product-adoption/SKILL.md) | Удастся ли новичку пройти пример, а затем самостоятельно выполнить другую задачу? |
| [impact-analysis](skills/impact-analysis/SKILL.md) | Новая инструкция помогла читателям или просто собрала больше комментариев? |
| [instruction-maintenance](skills/instruction-maintenance/SKILL.md) | Сократи инструкции проекта, сохранив все условия выпуска. |
| [skill-evaluation](skills/skill-evaluation/SKILL.md) | Выясни, почему навык срабатывает на посторонние запросы. |
| [retrospective](skills/retrospective/SKILL.md) | Найди причины повторяющихся задержек в последних сессиях. |
| [route-subagents](skills/route-subagents/SKILL.md) | Раздели проверку между независимыми участниками и сверь их выводы. |

</details>

Мы опираемся на [исследования разработки ПО, ИИ и отклика аудитории](docs/ru/research/README.md). Чтобы узнать, как правка влияет на решения агента, [сравниваем версии навыка на одной и той же задаче](https://github.com/Muratovnik/assay/releases/tag/v0.51.1).

## Установка

Выберите клиент ниже или установите весь набор через Node.js из каталога проекта.

```sh
npx skills add Muratovnik/assay --skill "*"
```

<details>
<summary><strong>Codex</strong> · Плагин или навыки для проекта</summary>

Для [напоминаний и проверок перед запуском субагентов](docs/how-to/hooks.md) плагину нужен Python 3.11+ под командой `python`.

Для установки плагина выполните обе команды и перезапустите Codex.
Если удобнее через меню, выполните только первую и установите **Assay** через `/plugins`.

```sh
codex plugin marketplace add Muratovnik/assay
codex plugin add assay@assay
```

[Проверить плагин или добавить профили агентов](docs/ru/install.md#codex).

Если нужны только навыки для проекта без хуков, используйте эту команду.

```sh
npx skills add Muratovnik/assay -a codex --skill "*"
```

</details>

<details>
<summary><strong>Claude</strong> · Claude Code или Claude.ai</summary>

**Claude.ai** · [Загрузить один навык в ZIP-архиве](docs/ru/install.md#импорт-одного-навыка).

**Claude Code** · Для [напоминаний и проверок перед запуском субагентов](docs/how-to/hooks.md) плагину нужен Python 3.11+ под командой `python`. Выполните в терминале. Для текущего репозитория добавьте `--scope local` ко второй команде.

```sh
claude plugin marketplace add Muratovnik/assay
claude plugin install assay@assay
```

В открытом чате Claude Code вместо команд терминала введите по очереди две строки.

```text
/plugin marketplace add Muratovnik/assay
/plugin install assay@assay
```

Начните новую сессию или выполните `/reload-plugins`.

Если нужны только навыки для проекта без хуков, используйте эту команду.

```sh
npx skills add Muratovnik/assay -a claude-code --skill "*"
```

</details>

<details>
<summary><strong>Gemini</strong> · Браузер, Mac или Gemini CLI</summary>

**В браузере или на Mac** [подготовьте папку `test-audit`](docs/ru/install.md#импорт-одного-навыка), затем выберите её через **Customize → Skills → Create → Upload**.

**Gemini CLI** · Выберите одну команду. Для своей учётной записи используйте встроенный установщик.

```sh
gemini skills install https://github.com/Muratovnik/assay.git --path skills
```

Для текущего проекта используйте `npx`.

```sh
npx skills add Muratovnik/assay -a gemini-cli --skill "*"
```

Выполните `/skills reload` и `/skills list` в Gemini CLI и найдите `test-audit`.

</details>

<details>
<summary><strong>Google Antigravity</strong> · Для текущего проекта</summary>

```sh
npx skills add Muratovnik/assay -a antigravity --skill "*"
```

Проверьте установку командой `npx skills list`.

</details>

<details>
<summary><strong>Cursor</strong> · Для текущего проекта</summary>

```sh
npx skills add Muratovnik/assay -a cursor --skill "*"
```

Проверьте установку командой `npx skills list`.

</details>

<details>
<summary><strong>GitHub Copilot</strong> · Для вашей учётной записи</summary>

```sh
npx skills add Muratovnik/assay -g -a github-copilot --skill "*"
```

Проверьте установку командой `npx skills list -g`.

[Для общего проекта в VS Code скопируйте папки в `.github/skills/`.](docs/ru/install.md#установка-вручную)

</details>

<details>
<summary><strong>OpenCode</strong> · Для текущего проекта</summary>

```sh
npx skills add Muratovnik/assay -a opencode --skill "*"
```

Проверьте установку командой `npx skills list`.

</details>

[Установка вручную](docs/ru/install.md#установка-вручную) · [Один навык](docs/ru/install.md#один-навык) · [Обновление](docs/ru/install.md#обновление) · [Удаление](docs/ru/install.md#удаление)

## Первый запуск

Откройте новую сессию. Если в клиенте есть список навыков, выберите `test-audit`.

```text
Примени test-audit к этим тестам. Доставка бесплатна при заказе от 50 долларов.

assert free_shipping(49) is False
assert free_shipping(51) is True

Какую ошибку пропустят оба теста? Предложи один тест, который её поймает.
```

Ожидаемый ответ — `assert free_shipping(50) is True`. Оба исходных теста пройдут,
даже если в коде написано `total > 50`. Только при сумме ровно в 50 долларов
результаты `>` и `>=` различаются.

[Разбор реального патча от пропущенного теста до проверенного исправления](docs/examples.md).

---

[Руководство по установке](docs/ru/install.md) · [Настройка проекта](docs/how-to/project-conditions.md) · [Участие в разработке](CONTRIBUTING.ru.md) · [Безопасность](SECURITY.ru.md) · [Лицензия MIT](LICENSE)
