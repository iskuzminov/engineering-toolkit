# Toolkit Core

Переносимые правила, Skills, агенты и шаблоны, общие для трёх направлений Toolkit.

## Состав

| Каталог | Содержимое |
|---|---|
| `agents/` | Определения агентов `researcher`, `architect`, `developer` — этап 3 дорожной карты |
| `skills/` | Skills в формате `SKILL.md`: `technical-research`, `architecture-design`, `technical-writing`, `code-review` — этап 3 |
| `rules/` | Общие инструкции для агентов |
| `templates/` | Шаблоны заметок базы знаний, ADR и другой документации |

## Границы

Содержимое этого каталога не зависит от агентной среды. Поля и форматы, специфичные для OpenCode 2, добавляет [адаптер](../adapters/opencode/README.md) при установке в Workspace.
