# Engineering Toolkit

Переносимый, версионируемый в Git инструментарий для исследования и базы знаний, архитектуры и разработки. Подробности — в [концепции и реестре решений](docs/01-engineering-toolkit.md).

## Состояние

Этап 4 из 16 дорожной карты: реализованы `engkit bootstrap`, `update` и `status` с манифестом `.toolkit/manifest.json` и воспроизводимыми фикстурами Test Workspace. База знаний и остальные направления пока не реализованы.

## Структура

| Каталог | Назначение |
|---|---|
| `core/` | Toolkit Core: переносимые агенты, Skills, правила и шаблоны |
| `adapters/opencode/` | OpenCode Adapter: настройки и разрешения для OpenCode 2 |
| `research/knowledge-base/` | База знаний: Python-пакет `toolkit_kb` |
| `architecture/` | Architecture Toolkit |
| `development/` | Development Toolkit |
| `lifecycle/` | Установка и обновление: Python-пакет `toolkit` |
| `presets/obsidian/` | Пресет Obsidian Vault |
| `testing/test-workspace/` | Фикстуры и описание Test Workspace |
| `docs/` | Концепция, дорожная карта, спецификации, соглашения |

## Работа с репозиторием

Нужны Python 3.12+ и [uv](https://docs.astral.sh/uv/).

```bash
uv sync                 # создать окружение и установить пакеты
uv run pytest           # тесты
uv run engkit version      # проверка командной строки установщика
```

Утилита `engkit` в текущем проекте (псевдоним `toolkit` сохранён):

```bash
uv tool install --editable ./lifecycle
engkit status ../engineering-toolkit-test-workspace
```

## Документы

- [Концепция и реестр решений](docs/01-engineering-toolkit.md)
- [Дорожная карта](docs/02-roadmap.md)
- [Детализация и открытые вопросы](docs/03-specifications.md)
- [Соглашения репозитория](docs/conventions.md)
