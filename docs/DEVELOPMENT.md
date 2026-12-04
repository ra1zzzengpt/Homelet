# Сборка и проверки

Все команды ниже выполняются из корня репозитория. Python 3.10+; для Java-тестов — JDK 17+. Pip-зависимостей нет.

## Проверки перед PR

```sh
python3 scripts/check.py
python3 scripts/build-themes.py
python3 installers/homelet/tests/test_installer.py
python3 -m unittest discover -s apps/server-agent/tests
python3 apps/devwidgets/tests/run.py
```

`check.py` проверяет синтаксис Python, JSON/XML, shell-скрипты, относительные ссылки документации, целостность архивов, контрольные суммы APK и наличие файлов, нужных Homelet. Команда ничего не устанавливает.

Тесты Homelet работают в временных каталогах и подменяют установку пакетов. Проверки Lua-конфига выполняются при наличии Hyprland; без него пропускаются. Тесты агента сервера проверяют разбор `/proc`, Docker API через подставной Unix-сокет, клиент Waybar, токен-аутентификацию, чтение токена из файла и запись `ssh.json`/`agent.token` без внешней сети. DevWidgets тестирует календарь, настройки, изоляцию кэша и переключение звука с подставными Android-компонентами, без устройства и сети.

Эти же команды запускает GitHub Actions на Python 3.10 и 3.14. В CI не устанавливаются дотсы, не запускаются desktop-приложения и не используется релизный ключ Android. Настоящие звуки/DND, Wayland и внешний вид проверяются на устройстве отдельно.

## Темы

```sh
# Все пять тем
python3 scripts/build-themes.py

# Только нужная
python3 themes/clion/build.py
python3 themes/zen/build.py
```

Скрипты используют только стандартную библиотеку Python и пишут готовые файлы в `dist/` соответствующей темы. Коммить обновлённые установочные файлы вместе с исходниками; в описании PR укажи приложение и версию, на которой проверял оформление.

## Android

```sh
python3 apps/devwidgets/build.py
# Если SDK уже скачан:
python3 apps/devwidgets/build.py --offline
```

Нужны Android Platform 35 и Build Tools 35.0.0; сборщик умеет скачать отсутствующие инструменты. Результат — APK, архив исходников и `SHA256SUMS` в `apps/devwidgets/dist/`.

Каталог `apps/devwidgets/signing/` содержит локальный ключ и пароль. Сборка на новом checkout создаёт собственный ключ: такой APK не обновит уже установленную версию с другой подписью. Для совместимого релиза нужен прежний ключ; его не нужно добавлять в Git или исходный ZIP. Старые сборки можно держать в `.local/archive/` или публиковать вручную в GitHub Releases.

## Плагин License Header

```sh
cd apps/license-header
JAVA_HOME=/usr/lib/jvm/java-21-openjdk ./gradlew build
JAVA_HOME=/usr/lib/jvm/java-21-openjdk ./gradlew buildPlugin
```

Нужен JDK 21; Gradle скачивается через wrapper. Тесты запускаются той же командой
`build`. Готовый архив — `build/distributions/license-header-1.0.0.zip`; его
устанавливают через **Settings → Plugins → Install Plugin from Disk**. Подробности
и описание пресетов: [apps/license-header](../apps/license-header/README.md).

## Плагин Docker Build

```sh
cd apps/docker-build
JAVA_HOME=/usr/lib/jvm/java-21-openjdk ./gradlew build
JAVA_HOME=/usr/lib/jvm/java-21-openjdk ./gradlew buildPlugin
```

Нужен JDK 21; Gradle скачивается через wrapper. Готовый архив —
`build/distributions/docker-build-1.0.0.zip`. Подробности:
[apps/docker-build](../apps/docker-build/README.md).

## Установщик

```sh
bash install.sh --dry-run
python3 homelet.py --plan installers/homelet/example-plan.json --dry-run
```

Код мастера и работы с файлами — в `installers/homelet/`. При изменении структуры обновляй пути в `core.py`, команды документации и тесты. Подробности установки и отката: [Homelet](../installers/homelet/README.md).
