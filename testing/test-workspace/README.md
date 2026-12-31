# Test Workspace

Изолированное, воспроизводимое и безопасное для удаления пространство для проверки Bootstrap, Update и сквозных сценариев (DEC-07). Сам Test Workspace создаётся установщиком вне этого репозитория.

## Фикстуры

| Путь | Содержимое |
|---|---|
| `fixtures/opencode.jsonc` | Пользовательская конфигурация OpenCode в корне Workspace |
| `fixtures/research/` | Тестовый Vault: заметка Markdown и пользовательская настройка `.obsidian/appearance.json` |
| `fixtures/architecture/` | Пример ADR |
| `fixtures/development/` | Тестовый Python-код и тест |

Фикстуры копируются в отдельный временный каталог перед `supertool bootstrap research`; установщик не должен изменять эти пользовательские файлы.

## Что проверяется

Bootstrap профиля `research`, инициализация Vault и пресета Obsidian, повторная установка, Update, конфликтные изменения, сохранность пользовательских файлов и неизменность Vault при Update (см. `lifecycle/tests/test_installer.py` и `research/knowledge-base/tests/`).
