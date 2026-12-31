# Lifecycle

Установка и обновление Engineering Toolkit в Workspace. Python-пакет `supertool`, командная строка `supertool`.

## Установка утилиты

```bash
uv tool install --editable ./lifecycle
supertool init ../my-workspace research
supertool status ../my-workspace
supertool help
supertool version
```

## Глобальное обновление

При editable-установке изменения кода из репозитория подхватываются сразу. После изменения зависимостей, ресурсов или состава пакета переустановите утилиту:

```bash
uv tool install --editable ./lifecycle --force
uv tool list
supertool version
```

Если пакет установлен не в editable-режиме, обновление выполняется командой `uv tool upgrade supertool` (имя установленного пакета — `supertool`, команда — `supertool`). Если каталог с командами не входит в `PATH`, поможет `uv tool update-shell`.

## Команды

| Команда | Назначение | Этап дорожной карты |
|---|---|---|
| `supertool version` | Показать версию установщика | 1 |
| `supertool help [КОМАНДА]` | Показать справку по утилите или команде | 5 |
| `supertool init <ПУТЬ> <профиль> [--vault PATH \\| --vault-name NAME]` | Инициализировать новый каталог Toolkit | 4–5 |
| `supertool bootstrap <профиль> [--workspace PATH] [--vault PATH \\| --vault-name NAME]` | Установить Toolkit в существующий каталог | 4–5 |
| `supertool update [WORKSPACE]` | Обновить управляемые файлы в Workspace | 4 — минимум, 14 — полностью |
| `supertool status [WORKSPACE]` | Показать состояние установки, профиль и Vault | 4 |

Профиль обязателен. Доступные профили:

| Профиль | Агент | Описание |
|---|---|---|
| `research` | `researcher` | Исследование материалов и пополнение базы знаний |
| `architecture` | `architect` | Архитектурные решения, ADR, компромиссы |
| `development` | `developer` | Разработка, тестирование, Code Review |

В любом профиле создаётся база знаний (Obsidian Vault: коллекции, таксономия, SQLite, пресет с Notebook Navigator и шрифтами). `--workspace` по умолчанию — текущий каталог. Если `--vault` не задан, Vault создаётся в Workspace под именем из `--vault-name` (по умолчанию `.kbv`). Если указан путь к существующей базе знаний, она подключается без копирования и перезаписи пользовательских файлов. `--vault` и `--vault-name` взаимоисключающие.

`init` и `bootstrap` можно повторять: они идемпотентны, не перезаписывают файлы, изменённые пользователем, и досоздают только отсутствующие файлы Vault. `update` требует уже установленный Toolkit и Vault не изменяет; старый манифест без профиля поддерживается как установка без профиля.

## Плагины Obsidian

Community-плагины (включая **Notebook Navigator**) копируются в Vault, но требуют включения в настройках самого Obsidian: **Settings → Community plugins → Notebook Navigator → Enable**. Это стандартное поведение Obsidian — установщик не может включить плагин от имени пользователя.

## Правила

- Изменяются только управляемые файлы: каталоги `.toolkit/` и `.opencode/` в Workspace.
- `.toolkit/` хранит манифест установки `manifest.json`: версию Toolkit, версию supertool, профиль, путь к Vault, список файлов и их SHA-256. По нему `update` и `status` распознают файлы, изменённые пользователем.
- Пользовательские файлы не перезаписываются. Файл, содержимое которого отличается от манифеста, пропускается с предупреждением.
- Устаревшие управляемые файлы удаляются при `update`, только если пользователь их не менял.
- Vault — пользовательские данные: `bootstrap` создаёт только отсутствующее, а `update` его не трогает.

## Состав установки

| Источник Toolkit | Файл в Workspace |
|---|---|
| `core/rules/*.md` | `.toolkit/rules/*.md` |
| `core/templates/*.md` | `.toolkit/templates/*.md` |
| `research/knowledge-base/src/toolkit_kb/resources/templates/*.md` | `.toolkit/templates/notes/*.md` |
| `core/skills/*/SKILL.md` | `.opencode/skills/*/SKILL.md` |
| Агенты выбранного профиля из `core/agents/` + адаптер | `.opencode/agents/*.md` |
| `adapters/opencode/opencode.json` | `.opencode/opencode.json` |

В Development Environment Toolkit (этот репозиторий) `TOOLKIT_SOURCE` можно задать явно; по умолчанию корень репозитория находится по расположению пакета (рядом должны быть `core/manifest.yaml` и `adapters/opencode/manifest.yaml`).