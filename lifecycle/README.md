# Lifecycle

Установка и обновление Engineering Toolkit в Workspace. Python-пакет `toolkit`, командная строка `ekit` (псевдоним `toolkit` сохранён).

## Установка утилиты

```bash
uv tool install --editable ./lifecycle
ekit bootstrap research --workspace ../my-workspace --vault-name "База знаний"
ekit status ../my-workspace
ekit help
ekit version
```

## Глобальное обновление

При editable-установке изменения кода из репозитория подхватываются сразу. После изменения зависимостей, ресурсов или состава пакета переустановите утилиту:

```bash
uv tool install --editable ./lifecycle --force
uv tool list
ekit version
```

Если пакет установлен не в editable-режиме, обновление выполняется командой `uv tool upgrade toolkit` (имя установленного пакета — `toolkit`, команды — `ekit` и `toolkit`). Если каталог с командами не входит в `PATH`, поможет `uv tool update-shell`.

## Команды

| Команда | Назначение | Этап дорожной карты |
|---|---|---|
| `ekit version` | Показать версию установщика | 1 |
| `ekit help [КОМАНДА]` | Показать справку по утилите или команде | 5 |
| `ekit bootstrap research [--workspace PATH] [--vault PATH \| --vault-name NAME]` | Установить Toolkit и инициализировать Vault | 4–5 |
| `ekit update [WORKSPACE]` | Обновить управляемые файлы в Workspace | 4 — минимум, 14 — полностью |
| `ekit status [WORKSPACE]` | Показать состояние установки, профиль и Vault | 4 |

Профиль `bootstrap` обязателен; на этапе 5 доступен только `research`. Профиль `research` устанавливает только агента `researcher` (без `architect` и `developer`). `--workspace` по умолчанию — текущий каталог. Если `--vault` не задан, Vault создаётся в Workspace под именем из `--vault-name` (по умолчанию `.kbv`). `--vault` и `--vault-name` взаимоисключающие.

`bootstrap` можно повторять: он идемпотентен, не перезаписывает файлы, изменённые пользователем, и досоздаёт только отсутствующие файлы Vault. `update` требует уже установленный Toolkit и Vault не изменяет; старый манифест без профиля поддерживается как установка без профиля.

## Плагины Obsidian

Community-плагины (включая **Notebook Navigator**) копируются в Vault, но требуют включения в настройках самого Obsidian: **Settings → Community plugins → Notebook Navigator → Enable**. Это стандартное поведение Obsidian — установщик не может включить плагин от имени пользователя.

## Правила

- Изменяются только управляемые файлы: каталоги `.toolkit/` и `.opencode/` в Workspace.
- `.toolkit/` хранит манифест установки `manifest.json`: версию Toolkit, профиль, путь к Vault, список файлов и их SHA-256. По нему `update` и `status` распознают файлы, изменённые пользователем.
- Пользовательские файлы не перезаписываются. Файл, содержимое которого отличается от манифеста, пропускается с предупреждением.
- Устаревшие управляемые файлы удаляются при `update`, только если пользователь их не менял.
- Vault — пользовательские данные: `bootstrap` создаёт только отсутствующее, а `update` его не трогает.

## Состав установки

| Источник Toolkit | Файл в Workspace |
|---|---|
| `core/rules/*.md` | `.toolkit/rules/*.md` |
| `core/templates/*.md` | `.toolkit/templates/*.md` |
| `research/knowledge-base/src/toolkit_kb/resources/templates/*.md` | `.toolkit/templates/notes/*.md` (профиль `research`) |
| `core/skills/*/SKILL.md` | `.opencode/skills/*/SKILL.md` |
| `core/agents/*.md` + адаптер | `.opencode/agents/*.md` |
| `adapters/opencode/opencode.json` | `.opencode/opencode.json` |

В Development Environment Toolkit (этот репозиторий) `TOOLKIT_SOURCE` можно задать явно; по умолчанию корень репозитория находится по расположению пакета (рядом должны быть `core/manifest.yaml` и `adapters/opencode/manifest.yaml`).
