# Homelet

<p align="center"><img src="logo.png" alt="Homelet" width="192"></p>

Вайбкод-проект с тёмными темами и дотсами, которыми я пользуюсь на постоянной основе. Темы приложений используют почти чёрные поверхности, серые детали и белый текст. Дотсы развиваются в стиле Pixel Material You: нейтральные серые акценты, мягкие формы и согласованные экраны входа и блокировки. В IDE сохраняется привычная подсветка синтаксиса Islands Dark.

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
| Циферблаты Homelet Bubble, Pixel и Stretch для Wear OS | [apps/watchface](apps/watchface/README.md) |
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

## На часы: Wear Installer 2

[Скачать Homelet Bubble 1.1](apps/watchface/dist/Homelet-Bubble-1.1.apk) —
циферблат для Wear OS 4+ с формой цифр по [clock.jpg](clock.jpg).
Это отдельное приложение **Homelet Bubble**; шесть полей настраиваются на часах.
[Превью и подробности](apps/watchface/README.md).

1. Установи [Wear Installer 2](https://play.google.com/store/apps/details?id=org.freepoc.wearinstaller2)
   на Android-телефон. Сохрани APK циферблата в «Загрузки» телефона.
2. Подключи телефон и часы к одной Wi-Fi сети. На часах нажимай номер сборки
   в сведениях о системе до включения режима разработчика.
3. В параметрах разработчика включи **ADB debugging** и **Wireless debugging**.
   Введи показанный IP часов в Wear Installer 2 и нажми **Done**.
4. В меню приложения выбери **Pair with watch → Enable**, на часах —
   **Pair new device**. Введи в приложении `код_сопряжения порт_сопряжения`
   через пробел и нажми **Done**. Дождись успешного сопряжения.
5. Вернись на основной экран беспроводной отладки часов. Укажи в Wear Installer 2
   порт подключения рядом с IP. **Это другой порт, не порт сопряжения.**
6. Выбери **Custom APK → Homelet-Bubble-1.1.apk → Install**.
7. Удерживай текущий циферблат на часах → добавление циферблата → **Homelet Bubble**.
   Через **Изменить** назначь данные шести полям. Беспроводную отладку можно выключить.

При повторной установке сопряжение обычно уже сохранено; сверь актуальные IP
и порт подключения. [Инструкция разработчика Wear Installer 2](https://freepoc.org/wear-installer-2-help-page/).

## Проверки и сборка

```sh
python3 scripts/check.py
python3 scripts/build-themes.py
python3 installers/homelet/tests/test_installer.py
python3 apps/devwidgets/tests/run.py
```

Для Python-скриптов нужен Python 3.10+, для тестов виджетов — JDK 17+. [Подробная инструкция](docs/DEVELOPMENT.md) описывает сборку APK и работу с локальными настройками.

Это личный проект, который постепенно допиливается под повседневное использование. Можно забрать весь набор или только нужные части и настроить их под себя.
