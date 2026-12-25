# Artisha Glow для Android — beta 1.1.0

Нативный мобильный порт Windows‑версии Artisha Glow 1.1.0. Kotlin, Jetpack Compose, Bluetooth Low Energy. Без аккаунтов, рекламы и телеметрии.

## Скачать и установить

1. Скачайте `ArtishaGlow-1.1.0-android.apk` со страницы [Releases](https://github.com/singularitypage/ArtishaGlow/releases/latest).
2. Откройте APK на Android и разрешите установку из этого источника, когда система спросит.
3. При первом нажатии «Найти устройства» разрешите доступ к Bluetooth (на Android 11 и ниже — также службы геолокации). Доступ к микрофону запрашивается только после нажатия «Включить микрофон».
4. Включите ленту и гирлянду. Если их уже держит Windows‑версия или телефонное приложение производителя — закройте его: контроллер принимает одно BLE‑соединение.

APK: `versionName 1.1.0`, `versionCode 11000`, package `com.artisha.glow`, minSdk 26 (Android 8.0), targetSdk 36. Подписан отладочным ключом Android Debug (CN=Android Debug) — это бета‑сборка для тестирования, Android покажет установку из неизвестного источника.

## Что уже есть

- **Пульт:** выбор цели «Лента / Гирлянда / Обе», включение и выключение, HSL‑подбор цвета (оттенок, насыщенность, светлота), быстрые цвета и сцены, яркость, Boost гирлянды 101–255, скорость.
- **Эффекты:** 22 классических эффекта, все 234 узора MELK с поиском и фильтром по 9 категориям, 8 микрофонных режимов и чувствительность гирлянды. Каждый эффект запускается прямо с телефона.
- **Таймер:** выключить или включить выбранные устройства через 15/30/60/120 минут, обратный отсчёт и отмена. Таймер живёт, пока Android не закрыл процесс приложения.
- **Датчики и звук:** аудит GATT и честный статус напряжения; живой метр голоса с микрофона телефона (0–100 %, dBFS, пик, «ГОЛОС ОБНАРУЖЕН»), порог чувствительности и прослушивание в динамике. Аудио не записывается.
- **Ещё:** диалекты яркости MELK, статус устройств и GATT, ссылки на GitHub и релизы.

Напряжение и звук с микрофона самих контроллеров не читаются — это ограничение железа и прошивки, проверенное в [FEASIBILITY.md](../docs/FEASIBILITY.md). В Android вместо этого показывается GATT‑отчёт и метр телефона, помеченный «альтернатива, только телефон».

### Пока нет в Android‑бете

Расписание по дням недели, автозапуск, избранное, журнал/HEX‑консоль и фоновое выполнение таймера после убийства процесса. Всё это осталось в Windows‑версии.

## Скриншоты

| Пульт | Эффекты |
|---|---|
| ![Пульт](../docs/mobile/control.png) | ![Эффекты](../docs/mobile/effects.png) |

| Таймер | Датчики и звук |
|---|---|
| ![Таймер](../docs/mobile/timer.png) | ![Датчики](../docs/mobile/sensors.png) |

## Разрешения

- `BLUETOOTH_SCAN`, `BLUETOOTH_CONNECT` (Android 12+) — поиск и подключение к ELK‑BLEDOM / MELK‑OA10. Без сопряжения (bonding) и без геолокации (`neverForLocation`).
- `BLUETOOTH`, `BLUETOOTH_ADMIN`, `ACCESS_FINE_LOCATION` (только Android 11 и ниже) — старый BLE API.
- `RECORD_AUDIO` — только для метра голоса телефона; запрос происходит по нажатию кнопки. Звук не сохраняется и не передаётся в сеть.

Данные (цвета, яркость, диалект, порог) хранятся в локальных SharedPreferences. INTERNET отсутствует в манифесте приложения.

## Структура Android‑исходников

| Файл | Назначение |
|---|---|
| `app/src/main/java/com/artisha/glow/GlowProtocol.kt` | Кадры ELK/MELK, классика, узоры, микрофон, диалекты яркости |
| `GlowCatalog.kt` | 22 классических + 234 узора + 8 микрофонных режимов, сцены |
| `GlowBleManager.kt` | Сканирование, GATT 0xFFF0/0xFFF3, подключение, последовательная очередь записей |
| `GlowMicMonitor.kt` | AudioRecord, RMS dBFS, порог и голос, AudioTrack‑прослушивание |
| `GlowViewModel.kt` | Состояние, команды, пресеты, таймер, SharedPreferences |
| `ui/*Screen.kt` | Экраны пульта, эффектов, Таймера, Датчиков, Ещё; тёмно‑синяя тема #0B1D2F |
| `app/src/main/assets/garland_patterns.json` | Тот же локализованный каталог 234 узоров, что и в Windows |

## Сборка и тесты

Нужны JDK 17 и Android SDK с платформой 36 (build-tools 36.0.0). Переменные `JAVA_HOME`, `ANDROID_HOME` / `ANDROID_SDK_ROOT` — по вашей установке.

```bash
cd android
./gradlew testDebugUnitTest        # 16 JVM-тестов, включая Robolectric Compose UI smoke
./gradlew assembleRelease          # -> app/build/outputs/apk/release/app-release.apk
```

На Windows используйте `gradlew.bat`. Оффлайн‑Robolectric: задайте `ROBOLECTRIC_DEPENDENCY_DIR` на папку с `android-all-instrumented-15-robolectric-...jar` — сборка сама включит offline‑режим и `robolectric.graphicsMode=NATIVE`.

`testDebugUnitTest` также сохраняет пять Robolectric‑скриншотов в `app/build/screenshots/` — именно они разложены в [docs/mobile](../docs/mobile).

### Что проверено, а что нет

- Протокольные кадры побайтно сверены с Windows‑версией; каталоги 234/22/8 и кадры проходят JUnit.
- Compose UI поднимается под Robolectric: все пять вкладок отрисовываются, кнопка «Открыть микрофонные режимы гирлянды» открывает нужную вкладку.
- Реальный BLE‑стек на физическом смартфоне и его микрофон в CI не проверялись: Android‑эмулятор в среде сборки не запускается без гипервизора. Это то, что предстоит проверить на телефоне; Windows‑версия BLE проверялась на реальных ELK‑BLEDOM и MELK‑OA10.

## Лицензии

Код Artisha Glow — MIT (см. [LICENSE](../LICENSE)). AndroidX, Jetpack Compose, Kotlin и kotlinx.coroutines — Apache License 2.0; полный текст — [licenses/APACHE-2.0.txt](../licenses/APACHE-2.0.txt). Общий список — [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
