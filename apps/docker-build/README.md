# Docker Build

Плагин для JetBrains IDE: добавляет на главную панель инструментов рядом с
кнопками **Run** и **Build** кнопку с логотипом Docker.

Плагин работает в IntelliJ IDEA, CLion, RustRover, PyCharm, GoLand, WebStorm,
DataGrip и других IDE на платформе IntelliJ 2025.3 и новее (сборка 253+).

## Что умеет

- Кнопка **Docker Build** рядом с **Run** / **Build** на главной панели
  инструментов (поддерживается как New UI, так и классический toolbar) и в меню
  **Tools**.
- Кнопка активна только тогда, когда в корне открытого проекта есть файл
  `Dockerfile`. Если его нет, кнопка остаётся неактивной.
- При нажатии открывает встроенный **Terminal** в корне проекта и запускает
  `sudo docker build .`.

## Сборка

Нужен JDK 21. Gradle скачается через wrapper.

```sh
cd apps/docker-build
JAVA_HOME=/usr/lib/jvm/java-21-openjdk ./gradlew build
```

Готовый архив плагина:

```text
build/distributions/docker-build-1.0.0.zip
```

Текущая собранная версия лежит в `dist/docker-build-1.0.0.zip`, рядом
`SHA256SUMS` для проверки.

Запуск тестов:

```sh
JAVA_HOME=/usr/lib/jvm/java-21-openjdk ./gradlew test
```

## Установка

1. Откройте **Settings → Plugins**.
2. Нажмите шестерёнку → **Install Plugin from Disk...**.
3. Выберите `dist/docker-build-1.0.0.zip` (или свежую сборку из
   `build/distributions/`).
4. Перезапустите IDE.

Если кнопки не видно на панели, включите её через **Customize Toolbar** или
воспользуйтесь меню **Tools → Docker Build**.

## Структура

```text
src/main/kotlin/dev/homelet/dockerbuild/
  DockerBuildAction.kt       кнопка панели инструментов и запуск в Terminal
  DockerProjectDetector.kt   определение корня проекта и проверка Dockerfile
```

Участие в разработке плагина отражено в [CONTRIBUTORS.md](CONTRIBUTORS.md).
