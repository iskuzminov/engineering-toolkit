# Toolkit Core

Переносимые правила, Skills, агенты и шаблоны, общие для трёх направлений Toolkit.

## Состав

| Каталог | Содержимое |
|---|---|
| `agents/` | `researcher`, `architect`, `developer` — роли и границы ответственности |
| `skills/` | `technical-research`, `architecture-design`, `technical-writing`, `code-review` в формате `SKILL.md` |
| `rules/` | `common.md` — общие правила агентов |
| `templates/` | `adr.md` — архитектурное решение; шаблоны заметок базы знаний принадлежат Research Toolkit |

## Границы

Содержимое этого каталога не зависит от агентной среды. Поля и форматы, специфичные для OpenCode 2 (`mode`, `permissions`, подключение Skills и агентов), добавляет [адаптер](../adapters/opencode/README.md) при установке в Workspace.

В Development Environment Toolkit (этот репозиторий) Skills подключены из `core/skills` через `.opencode/opencode.json`, а определения агентов продублированы адаптированными файлами в `.opencode/agents/`. На этапе 4 установщик будет генерировать их из Toolkit Core.
