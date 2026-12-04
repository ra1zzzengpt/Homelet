# Структура репозитория

```text
.
├── apps/devwidgets/      # Android: приложение, виджеты, тесты и APK
├── apps/docker-build/    # JetBrains: плагин сборки Docker из корня проекта
├── apps/license-header/  # JetBrains: плагин шапки лицензии
├── apps/server-agent/    # Метрики сервера для Waybar: Docker и JSON API
├── dots/hyprland/        # Hyprland, Waybar, Kitty, Fuzzel, Mako, SDDM
├── themes/
│   ├── clion/           # Плагин и цветовая схема
│   ├── rustrover/       # Плагин и цветовая схема
│   ├── telegram/        # Desktop и Android
│   ├── zen/             # Интерфейс браузера и сайты
│   └── firefox/         # Интерфейс браузера и сайты
├── installers/homelet/  # Мастер установки, пример плана и тесты
├── scripts/             # Общие команды проверки и сборки тем
├── docs/                # Документация разработчика
├── .github/             # CI и шаблоны issues/PR
├── homelet.py           # CLI из корня
└── install.sh           # Основная точка входа
```

У каждого компонента собственный README. Темы держат исходники в `src/` или `chrome/`, а готовые установочные файлы — в `dist/`. DevWidgets использует обычную структуру `app/src/main/` для Android.

## Что хранится в Git

Исходники, тесты, документация, примеры настроек и текущие установочные файлы. `dist/` намеренно включён: Homelet должен работать из checkout без Android SDK или самостоятельной сборки тем. Архивы и APK помечены в `.gitattributes` как сгенерированные файлы.

SDK, `build/`, ключи `signing/`, Python-кэш, настройки редактора и личные конфиги исключены из Git. Образцы личных настроек имеют суффикс `.example.json` / `.example.lua`; Homelet генерирует рабочие значения вне репозитория. Старые APK и личный профиль, сохранённые при реорганизации, находятся локально в игнорируемой `.local/` и не входят в новый checkout.

## Перенос со старой структуры

| Было в корне | Теперь |
| --- | --- |
| `clion-monochrome/` | `themes/clion/` |
| `rustrover-monochrome/` | `themes/rustrover/` |
| `telegram-monochrome/` | `themes/telegram/` |
| `zen-monochrome/` | `themes/zen/` |
| `firefox-monochrome/` | `themes/firefox/` |
| `hyprland-monocrome/` | `dots/hyprland/` |
| `devwidgets/` | `apps/devwidgets/` |
| `homelet/` | `installers/homelet/` |

Команды `bash install.sh` и `python3 homelet.py` не изменились. Пользовательские каталоги Homelet в XDG data/state, Android package ID, имена плагинов и папки CSS внутри браузерных профилей сохранены. Установленные через Homelet конфиги — отдельные копии, поэтому перемещение исходников их не затрагивает.

Если старая установка напрямую ссылалась на папку внутри этого checkout, потребуется переустановка через Homelet. Старый `dots/hyprland/uninstall.sh` оставлен для восстановления установок, сделанных прежним самостоятельным установщиком. Для Homelet используется `python3 homelet.py --restore`.
