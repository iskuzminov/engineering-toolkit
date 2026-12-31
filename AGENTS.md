# AGENTS.md

Инструкция для агентов, работающих с репозиторием Engineering Toolkit.

## Среда и команды

Нужен Python 3.12+ и [uv](https://docs.astral.sh/uv/).

- `uv sync` — создать `.venv` и установить рабочие пакеты (корневой `pyproject.toml` — uv workspace).
- `uv run pytest` — все тесты (`lifecycle/tests`, `research/knowledge-base/tests`; см. `testpaths` в корневом `pyproject.toml`).
- `uv run pytest <путь>` — один файл, например `uv run pytest lifecycle/tests/test_cli.py`; `-k <имя>` — один тест.
- `ekit version` — CLI установщика (входная точка `toolkit.cli:main`, пакет `toolkit`; псевдоним `toolkit` сохранён).
- `ekit bootstrap <профиль> --workspace <PATH> [--vault PATH | --vault-name NAME]` — установить Toolkit в существующий каталог; профили: `research` (только агент Researcher), `architecture` (только агент Architect), `development` (только агент Developer). В любом профиле создаётся база знаний (Vault).
- `ekit init <ПУТЬ> <профиль> [--vault PATH | --vault-name NAME]` — инициализировать новый каталог: скопировать базовые файлы Toolkit и применить профиль. Запускается из терминала до открытия каталога в OpenCode.
- `ekit update [WORKSPACE]`, `ekit status [WORKSPACE]` — обновить управляемые файлы или показать состояние; изменённые пользователем файлы пропускаются, Vault не перезаписывается.
- `uv tool install --editable ./lifecycle` — установить `ekit` в `~/.local/bin` для запуска без `uv run`; `uv tool install --editable ./lifecycle --force` — глобально переустановить после изменений зависимостей/состава пакета.
- Перед коммитом `uv run pytest` должен пройти.

## Структура

- `lifecycle/` — пакет `toolkit`: установка/обновление в Workspace; код в `src/toolkit/`.
- `research/knowledge-base/` — пакет `toolkit_kb`: база знаний; код в `src/toolkit_kb/`.
- `core/` — переносимое содержимое (агенты, Skills, правила, шаблоны), без настроек конкретной среды.
- `adapters/opencode/` — всё специфичное для OpenCode 2.
- `architecture/`, `development/` — материалы направлений; `presets/`, `testing/test-workspace/` — пресеты и фикстуры; `docs/` — концепция, дорожная карта, спецификации, соглашения.

Корневой `pyproject.toml` — виртуальный workspace (`tool.uv.package = false`), собственного пакета в корне нет.

## Версии

- Пакет `toolkit` реализует CLI `ekit` (`version`, `bootstrap research`, `update`, `status`); профиль `research` устанавливает только агента `researcher`; пакет `toolkit_kb` содержит фундамент базы знаний (Vault, таксономия, SQLite, метаданные, шаблоны).
- Версия пакета хранится только в `__init__.py` (`__version__`), `pyproject.toml` берёт её через hatch — менять нужно `__init__.py`.
- Остальные компоненты (сейчас `core`, `adapters/opencode`, пресеты) имеют `manifest.yaml` с `name`, `version`, `description`; строки в кавычках.

## Соглашения

- Идентификаторы — английский; документация, комментарии, docstring — русский.
- Ветка по умолчанию сейчас — `master` (хотя `docs/conventions.md` называет её `main`); ветки `feat/`, `fix/`, `docs/`, `chore/`; коммит `тип(область): что сделано` на русском, один логический шаг — один коммит.
- Новые решения (DEC-01…DEC-12, `docs/01-engineering-toolkit.md`) и изменения соглашений согласовывать с пользователем перед внедрением.
- Секреты не коммитить (`.env`, `*.local.json` в `.gitignore`); через переменные окружения и ссылки `{env:ИМЯ}`.
- Изменения идут только из Toolkit в Workspace (каталоги `.toolkit/`, `.opencode/`); `bootstrap research` дополнительно создаёт или дополняет Vault базы знаний (по умолчанию `.kbv/`), не перезаписывая существующие файлы. Пользовательские файлы, включая `opencode.jsonc`, не перезаписываются.
- `testing/test-workspace/` содержит только фикстуры; сам Test Workspace создаётся вне репозитория.

## Development Environment

- Конфигурация проекта — `.opencode/opencode.json` (OpenCode 2: `plugins`, `mcp.servers`, плагины закреплены точными версиями).
- Toolkit Core: правила в `core/rules/common.md`, Skills в `core/skills/*/SKILL.md`, агенты в `core/agents/`, шаблоны в `core/templates/`. В dev env Skills подключены через `skills: ["core/skills"]`, агенты продублированы в `.opencode/agents/` до появления установщика (этап 4).
- Контекст: `@upstash/context7-opencode@0.2.2`, `@plannotator/opencode@0.29.64` (`workflow: plan-agent`), MCP `github` (read-only, toolsets `repos,issues,pull_requests`) и `tinyfish` (через `permissions` разрешены только `search` и `fetch_content`).
- GitHub MCP берёт токен из `~/.config/opencode/github-token` через `{file:...}` (не коммитить); Context7 и TinyFish авторизованы через `/mcps` (OAuth). После правки конфигурации помогает `opencode reload`, проверка — `opencode mcp list` и `opencode plugin list`.

## Отсутствует в репозитории

CI-воркфлоуы, pre-commit и другие файлы правил (`cursor`, `copilot-instructions`) — не полагайтесь на них. Подробные соглашения — в `docs/conventions.md`.
