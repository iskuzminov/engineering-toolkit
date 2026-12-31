# Пресет Obsidian

Согласованный пресет Vault из [спецификаций](../../docs/03-specifications.md).

| Назначение | Выбор |
|---|---|
| Тема | Minimal |
| Навигация | Notebook Navigator |
| Диаграммы | Excalidraw |
| Интерфейс | Golos Text |
| Основной текст | IBM Plex Sans |
| Код | JetBrains Mono |
| Заголовки | Source Serif 4 |

## Состав

- `obsidian/` — файлы, копируемые в `<vault>/.obsidian/`: настройки, тема Minimal, плагины, сниппеты;
- `fonts/` — шрифты Golos Text, IBM Plex Sans, JetBrains Mono, Source Serif 4 и лицензии OFL (копируются в `<vault>/.kb/fonts/`).

## Установка

Пресет устанавливается при инициализации Vault профилем `research` (`supertool bootstrap research`). Копируются только отсутствующие файлы: существующие пользовательские настройки и заметки не перезаписываются, `supertool update` Vault не изменяет. Шрифты для отображения в Obsidian дополнительно должны быть установлены в системе пользователя.

Community-плагины (включая **Notebook Navigator**) копируются в Vault, но требуют включения в настройках самого Obsidian: **Settings → Community plugins → Notebook Navigator → Enable**.
