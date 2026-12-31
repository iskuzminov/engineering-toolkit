# OpenCode Adapter

Всё в Toolkit, что специфично для OpenCode 2. Остальные компоненты от него не зависят (DEC-02).

## Зона ответственности

По документации OpenCode 2 проект настраивается через:

- `.opencode/agents/<имя>.md` — агенты с полями `description`, `mode`, `model`, `permissions`;
- `.opencode/skills/<id>/SKILL.md` — Skills;
- `.opencode/opencode.json` — конфигурация: `plugins`, `mcp.servers`, `permissions`, `agents`;
- `{env:ИМЯ}` — ссылки на переменные окружения вместо секретов.

Адаптер описывает, что из Toolkit Core попадает в эти файлы Workspace и с какими настройками. Состав полей манифеста определяется на этапе 4 дорожной карты вместе с установщиком.

## Текущая конфигурация Development Environment

Этап 2: проектная конфигурация лежит в `.opencode/opencode.json` (формат OpenCode 2: `plugins`, `mcp.servers`).

| Интеграция | Конфигурация | Авторизация |
|---|---|---|
| Context7 | плагин `@upstash/context7-opencode@0.2.2` (MCP + Skill) | OAuth через `/mcps` или `CONTEXT7_API_KEY` |
| Plannotator | плагин `@plannotator/opencode@0.29.64`, `workflow: plan-agent`, `planningAgents: [plan]` | не требуется |
| GitHub MCP | remote `https://api.githubcopilot.com/mcp/readonly`, `X-MCP-Toolsets: repos,issues,pull_requests` | токен в `~/.config/opencode/github-token` через `{file:...}` |
| TinyFish | remote `https://agent.tinyfish.ai/mcp` | OAuth через `/mcps` |

Проверка: `opencode mcp list`, `opencode plugin list`. Для TinyFish в `permissions` запрещены все инструменты (`tinyfish_*`), кроме `tinyfish_search` и `tinyfish_fetch_content`. На этапе 4 конфигурация переедет в управляемый манифест адаптера.

## Установка в Workspace

`adapters/opencode/manifest.yaml` задаёт `install.directory`, `install.config` и `install.agent_mode`. Установщик:
- копирует `opencode.json` в `.opencode/opencode.json` (в нём пути к правилам `.toolkit/rules/common.md` и `{env:...}` для секретов);
- копирует Skills из `core/skills/` в `.opencode/skills/` (OpenCode находит их автоматически);
- генерирует `.opencode/agents/<имя>.md` из `core/agents/` с `mode: all` и переносит тело без изменений.

## Ограничения

- Секреты в адаптере и его манифестах не хранятся.
- Пользовательский `opencode.jsonc` в корне Workspace адаптер не изменяет.
- Версии плагинов закрепляются точно: диапазоны версий OpenCode обновляет автоматически каждые 24 часа.
