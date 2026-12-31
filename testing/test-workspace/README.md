# Test Workspace

Изолированное, воспроизводимое и безопасное для удаления пространство для проверки Bootstrap, Update и сквозных сценариев (DEC-07). Сам Test Workspace создаётся установщиком вне этого репозитория.

## Фикстуры

| Путь | Содержимое |
|---|---|
| `fixtures/opencode.jsonc` | Пользовательская конфигурация OpenCode в корне Workspace |
| `fixtures/research/` | Тестовый Vault: заметка Markdown |
| `fixtures/architecture/` | Пример ADR |
| `fixtures/development/` | Тестовый Python-код и тест |

Фикстуры копируются в отдельный временный каталог перед `toolkit bootstrap`; установщик не должен изменять эти пользовательские файлы.

## Что проверяется

Bootstrap, повторная установка, Update, конфликтные изменения и сохранность пользовательских файлов (см. `lifecycle/tests/test_installer.py`).
