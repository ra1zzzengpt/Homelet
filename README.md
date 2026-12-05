# Homelet

<p align="center"><img src="logo.png" alt="Homelet" width="192"></p>

Вайбкод-проект с тёмными темами и дотсами, которыми я пользуюсь на постоянной основе. Почти чёрные поверхности, серые детали, белый текст и минимум визуального шума. В IDE сохраняется привычная подсветка синтаксиса Islands Dark.

Здесь лежат мои настройки Hyprland, Waybar и Kitty, темы для CLion, RustRover, Telegram, Zen и Firefox, оформление Google, GitHub, YouTube и ChatGPT, а также Android-виджеты **DevWidgets**: квадратики активности GitHub, доступность сервера и переключатель Dev / Life. Для расширенного виджета сервера в Waybar есть небольшой агент метрик с Docker-развёртыванием.

[Установщик](installers/homelet/README.md) · [Структура проекта](docs/REPOSITORY.md) · [Разработка](CONTRIBUTING.md)

## Что внутри

| Компонент | Где искать |
| --- | --- |
| Hyprland, Waybar, Kitty, Fuzzel, Mako и SDDM | [dots/hyprland](dots/hyprland/README.md) |
| Тема CLion и отдельная цветовая схема | [themes/clion](themes/clion/README.md) |
| Тема RustRover и отдельная цветовая схема | [themes/rustrover](themes/rustrover/README.md) |
| Telegram Desktop и Android | [themes/telegram](themes/telegram/README.md) |
| Zen и оформление сайтов | [themes/zen](themes/zen/README.md) |
| Firefox и оформление сайтов | [themes/firefox](themes/firefox/README.md) |
| Циферблат Homelet Stretch для Pixel Watch | [apps/watchface](apps/watchface/README.md) |
| Android-виджеты DevWidgets | [apps/devwidgets](apps/devwidgets/README.md) |
| Агент метрик сервера для виджета SSH | [apps/server-agent](apps/server-agent/README.md) |
| Плагин License Header для JetBrains IDE | [apps/license-header](apps/license-header/README.md) |
| Плагин Docker Build для JetBrains IDE | [apps/docker-build](apps/docker-build/README.md) |
| Общий установщик Homelet | [installers/homelet](installers/homelet/README.md) |

## Установка

Из корня скачанного или клонированного репозитория, обычным пользователем:

```sh
bash install.sh
```

**Homelet** проведёт по шагам: компоненты → свои GitHub и сервер → программы и рабочие столы → профили приложений → зависимости и установка. Для Arch Linux доступны `pacman` и `yay`. Перед применением показывается план, прежние пользовательские конфиги сохраняются в резервную копию. Личные данные вводятся для своей установки; редактировать исходники не нужно.

[Инструкция Homelet: зависимости, профили и откат](installers/homelet/README.md).

## На телефон

Установи [DevWidgets 3.0](apps/devwidgets/dist/DevWidgets-3.0.apk), открой **GitHub and server settings**, введи свой ник, адрес и порт. Затем добавь виджеты на рабочий стол. Для Dev / Life понадобится разрешение Android на управление режимом «Не беспокоить».

## Проверки и сборка

```sh
python3 scripts/check.py
python3 scripts/build-themes.py
python3 installers/homelet/tests/test_installer.py
python3 apps/devwidgets/tests/run.py
```

Для Python-скриптов нужен Python 3.10+, для тестов виджетов — JDK 17+. [Подробная инструкция](docs/DEVELOPMENT.md) описывает сборку APK и работу с локальными настройками.

Это личный проект, который постепенно допиливается под повседневное использование. Можно забрать весь набор или только нужные части и настроить их под себя.
