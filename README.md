# Engineering Toolkit

Переносимый, версионируемый в Git инструментарий для исследования и базы знаний, архитектуры и разработки. Подробности — в [концепции и реестре решений](docs/01-engineering-toolkit.md).

## Состояние

Этап 5 из 16 дорожной карты: реализованы профиль `research` (`supertool bootstrap research`), установка Core и OpenCode Adapter, инициализация Vault базы знаний (структура коллекций, `.kb/`, таксономия, SQLite, пресет Obsidian и шаблоны заметок). Импорт и операции с артефактами — следующий этап.

## Структура

| Каталог | Назначение |
|---|---|
| `core/` | Toolkit Core: переносимые агенты, Skills, правила и шаблоны |
| `adapters/opencode/` | OpenCode Adapter: настройки и разрешения для OpenCode 2 |
| `research/knowledge-base/` | База знаний: Python-пакет `toolkit_kb` |
| `architecture/` | Architecture Toolkit |
| `development/` | Development Toolkit |
| `lifecycle/` | Установка и обновление: Python-пакет `supertool` |
| `presets/obsidian/` | Пресет Obsidian Vault |
| `testing/test-workspace/` | Фикстуры и описание Test Workspace |
| `docs/` | Концепция, дорожная карта, спецификации, соглашения |

## Работа с репозиторием

Нужны Python 3.12+ и [uv](https://docs.astral.sh/uv/).

```bash
uv sync                 # создать окружение и установить пакеты
uv run pytest           # тесты
uv run supertool version      # проверка командной строки установщика
```

Утилита `supertool` в текущем проекте:

```bash
uv tool install --editable ./lifecycle
supertool init ../my-workspace research          # подготовить каталог до открытия в OpenCode
supertool status ../my-workspace                  # проверить состояние
supertool version                                 # версия установщика
```

Глобальное обновление установленной утилиты после изменений репозитория:

```bash
uv tool install --editable ./lifecycle --force  # переустановить после изменения зависимостей/состава пакета
uv tool list                                    # проверить установленный пакет supertool и команду supertool
uv tool upgrade supertool                       # для установки не в editable-режиме
supertool version
```

## Работа внутри OpenCode

После инициализации каталога откройте его в OpenCode. Доступны слэш-команды:

- `/supertool version` — версия установщика
- `/supertool status` — состояние установки, профиль и Vault
- `/supertool update` — обновить управляемые файлы (не трогая пользовательские заметки)
- `/supertool bootstrap research` — применить профиль research к текущему Workspace

## Документы

- [Концепция и реестр решений](docs/01-engineering-toolkit.md)
- [Дорожная карта](docs/02-roadmap.md)
- [Детализация и открытые вопросы](docs/03-specifications.md)
- [Соглашения репозитория](docs/conventions.md)
