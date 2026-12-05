# Homelet Stretch · Pixel Watch

![Design preview](app/src/main/res/drawable/preview.png)

Циферблат с крупным вытянутым временем `HH:mm` и шестью настраиваемыми
complications: по три слева и справа. Чёрный фон, белый Homelet Display,
12/24-часовой формат и часовой пояс следуют настройкам часов. В always-on
боковые поля скрыты, время приглушено. Превью выше — макет с примерными данными,
не скриншот с устройства; иконки и подписи зависят от выбранного источника.

[Скачать Homelet-Stretch-1.0.apk](dist/Homelet-Stretch-1.0.apk).
Это отдельный APK для часов, не для телефона. Пакет `dev.homelet.watchface`.
Используется resource-only Watch Face Format 1 (Wear OS 4+), без фонового сервиса,
сетевых запросов и собственного опроса датчиков. Предназначен для Pixel Watch 4;
на физических часах и эмуляторе пока не проверен.

## Установка на часы

ПК и часы подключи к одной Wi-Fi сети. На часах включи режим разработчика
(несколько нажатий по номеру сборки в сведениях о ПО), затем ADB debugging и
Wireless debugging. В беспроводной отладке выбери сопряжение по коду.

На Arch для команды adb нужен пакет `android-tools`. Выполни из корня репозитория:

```sh
adb pair WATCH_IP:PAIRING_PORT
# Введи код с часов. Порт подключения отличается от порта сопряжения:
adb connect WATCH_IP:DEBUG_PORT
adb -s WATCH_IP:DEBUG_PORT install -r apps/watchface/dist/Homelet-Stretch-1.0.apk
```

IP и оба порта бери с экрана часов. После установки удерживай текущий циферблат,
открой добавление циферблата и выбери **Homelet Stretch**. Затем **Изменить** →
выбери одно из шести полей. После установки беспроводную отладку можно выключить.

Каждое поле поддерживает короткий текст, значение диапазона и монохромную иконку.
Можно назначить доступные на часах источники: погоду, батарею, шаги, пульс,
дату или ярлык приложения. Список зависит от установленных приложений и их
поддержки этих типов complications. Можно выбрать «Пусто».
Начальные источники: батарея / шаги / дата слева, пульс / восход-закат / день
недели справа. Если источник недоступен или требует разрешения, выбери его
в редакторе и выдай разрешение либо замени другим. Нажатия обрабатывает Wear OS
через действие выбранного источника.

## Сборка и проверки

```sh
python3 apps/watchface/build.py --offline
python3 apps/watchface/tools/check_layout.py
```

Сборка использует SDK-helper из `apps/devwidgets/build.py`, JDK и Android SDK 35.
Без `--offline` недостающие Android-инструменты скачиваются. Не удаляй локальный
каталог `signing/`: ключ нужен для установки обновлений поверх текущей версии.
Он исключён из Git. Для следующего релиза увеличь versionCode/versionName
в манифесте и имя APK в build.py.

Для проверки официальной схемой Google:

```sh
python3 apps/watchface/build.py --offline --validator /path/to/wff-validator.jar
```

Проверено: официальный WFF validator (версия формата 1), сборка aapt2,
подпись APK, zipalign, отсутствие DEX, геометрия всех 1440 вариантов времени
и шести полей относительно круглого экрана. Проверка геометрии и генератор
макета требуют Pillow; обычная сборка — нет. Проверки не заменяют тестирование
на часах: остаются рендеринг шрифта, AOD и реальные источники complications.

Документация: [Watch Face Format](https://developer.android.com/training/wearables/wff/setup),
[complications](https://developer.android.com/training/wearables/wff/complications),
[Wi-Fi debugging](https://developer.android.com/training/wearables/get-started/debugging),
[официальный валидатор](https://github.com/google/watchface/releases).

Шрифт: [атрибуция](FONT-LICENSE.md), [SIL OFL](app/src/main/res/raw/inter_license.txt).

## Homelet Pixel — второй вариант

![Pixel design preview](pixel/src/main/res/drawable/preview.png)

[Homelet-Pixel-1.2.apk](dist/Homelet-Pixel-1.2.apk) устанавливается отдельно,
пакет `dev.homelet.watchface.pixel`. В списке циферблатов появится **Homelet Pixel**;
первый Homelet Stretch остаётся доступен. Настрой шесть полей заново для нового
варианта — они не переносятся между отдельными циферблатами.

Мини-виджеты увеличены с 72 до 84 единиц, значения — с 20 до 22, иконки —
с 18 до 22. В версии 1.1 оформление полностью монохромное: белые часы,
светло-серые данные и тёмно-серые фигурные подложки. Шесть разных контуров:
12-лучевая звезда, восьмилепестковый цветок, клевер, 16-волновая розетка,
шестилепестковый цветок и мягкая пятиконечная звезда. Контуры генерируются
локально скриптом `tools/pixel_shapes.py`; это оригинальные геометрические формы.
В версии 1.2 время расположено в две строки: часы сверху, минуты снизу,
без двоеточия. Используется округлый числовой шрифт на основе открытого
Google Sans Flex (ROND 100, weight 650). Пустые поля не показывают
подложку. В always-on формы и поля скрываются.

Версия 1.2 имеет тот же пакет и подпись, что Pixel 1.0 / 1.1, и устанавливается
поверх неё. Исходный Homelet Stretch не меняется.

Установка через уже сопряжённый Wear Installer 2: Custom APK → выбрать новый
APK → Install. На часах добавь Homelet Pixel и настрой поля.

```sh
python3 apps/watchface/build.py --variant pixel --offline --validator /path/to/wff-validator.jar
python3 apps/watchface/tools/pixel_preview.py
```

Проверены WFF, подпись, отсутствие кода, все 1440 комбинаций времени и отсутствие
перекрытий шести увеличенных слотов. Превью — макет, на физических часах новый
вариант пока не проверен. Для повторной генерации шрифта:
`python3 apps/watchface/tools/pixel_round_font.py /path/to/GoogleSansFlex.ttf`.
Точная версия исходного шрифта указана в FONT-LICENSE.md.
