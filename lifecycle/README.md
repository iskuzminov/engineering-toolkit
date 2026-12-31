# Lifecycle

Установка и обновление Engineering Toolkit в Workspace. Python-пакет `toolkit`, командная строка `engkit` (псевдоним `toolkit` сохранён).

## Установка утилиты

```bash
uv tool install --editable ./lifecycle
engkit status ../engineering-toolkit-test-workspace
```

## Команды

| Команда | Назначение | Этап дорожной карты |
|---|---|---|
| `engkit version` | Показать версию установщика | 1 |
| `engkit bootstrap [WORKSPACE]` | Установить Toolkit в Workspace | 4 |
| `engkit update [WORKSPACE]` | Обновить управляемые файлы в Workspace | 4 — минимум, 14 — полностью |
| `engkit status [WORKSPACE]` | Показать состояние установки | 4 |

Если `WORKSPACE` не указан, используется текущий каталог. `bootstrap` можно повторять: он идемпотентен и не перезаписывает файлы, изменённые пользователем. `update` требует уже установленный Toolkit.

## Правила

- Изменяются только управляемые файлы: каталоги `.toolkit/` и `.opencode/` в Workspace.
- `.toolkit/` хранит манифест установки `manifest.json`: версию Toolkit, список файлов и их SHA-256. По нему `update` и `status` распознают файлы, изменённые пользователем.
- Пользовательские файлы не перезаписываются. Файл, содержимое которого отличается от манифеста, пропускается с предупреждением.
- Устаревшие управляемые файлы удаляются при `update`, только если пользователь их не менял.

## Состав установки

| Источник Toolkit | Файл в Workspace |
|---|---|
| `core/rules/*.md` | `.toolkit/rules/*.md` |
| `core/templates/*.md` | `.toolkit/templates/*.md` |
| `core/skills/*/SKILL.md` | `.opencode/skills/*/SKILL.md` |
| `core/agents/*.md` + адаптер | `.opencode/agents/*.md` |
| `adapters/opencode/opencode.json` | `.opencode/opencode.json` |

В Development Environment Toolkit (этот репозиторий) `TOOLKIT_SOURCE` можно задать явно; по умолчанию корень репозитория находится по расположению пакета (рядом должны быть `core/manifest.yaml` и `adapters/opencode/manifest.yaml`).
