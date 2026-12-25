# Сторонние компоненты и лицензии

Artisha Glow использует следующие сторонние проекты. Полные тексты лицензий лежат в папке [`licenses/`](licenses/).

## Во время работы приложения

| Компонент | Версия | Лицензия | Примечание |
|---|---|---|---|
| **Python** | 3.14.4 | PSF License 2.0 | встроен в portable‑сборку; текст — `licenses/PYTHON-LICENSE.txt` |
| **Bleak** | 3.1.0 | MIT | Bluetooth LE через WinRT; `licenses/BLEAK-LICENSE.txt` |
| **winrt-runtime / winrt-windows-*** | 4.2.1 / 10.0.28000.3231 | MIT | Python projection of Windows Runtime; `licenses/WINRT-LICENSE.txt` |
| **PySide6 / Qt for Python** | 6.12.1 (Essentials) | LGPL‑3.0 / GPL‑3.0 (также доступна коммерческая) | динамически подключаемые библиотеки Qt: `QtCore`, `QtGui`, `QtWidgets`, `QtSvg`; тексты — `licenses/LGPL-3.0.txt`, `licenses/GPL-3.0.txt` |
| **Shiboken6** | 6.12.1 | LGPL‑3.0 / GPL‑3.0 | привязка Qt для Python |
| **typing_extensions** | 4.16.0 | PSF‑2.0 | зависимость Bleak |
| **Lucide Icons** | актуальный набор на дату сборки | ISC | контурные иконки интерфейса; `licenses/LUCIDE-LICENSE.txt` |
| **sounddevice** | 0.5.6 | MIT | захват микрофона ПК; `licenses/SOUNDDEVICE-LICENSE.txt` |
| **PortAudio** | из состава sounddevice | MIT | аудиоввод/вывод; `licenses/PORTAUDIO-LICENSE.txt` |
| **cffi** | 2.1.1 | MIT | зависимость sounddevice; `licenses/CFFI-LICENSE.txt` |
| **pycparser** | 3.12 | BSD‑3‑Clause | зависимость cffi; `licenses/PYCPARSER-LICENSE.txt` |

Qt и PySide6 распространяются по LGPLv3. Библиотеки Qt поставляются в виде отдельных DLL в `_internal/PySide6`; их можно заменить совместимой версией. Исходники Qt: https://code.qt.io/, документация: https://doc.qt.io/qtforpython-6/. Условия коммерческой лицензии Qt: https://www.qt.io/licensing/.

**Шрифты.** Интерфейс использует системные шрифты Windows (`Segoe UI Variable`, `Bahnschrift`, `Cascadia Mono`). Они не входят в поставку Artisha Glow.

## Android-версия

| Компонент | Версия | Лицензия | Примечание |
|---|---|---|---|
| **Kotlin / kotlinx.coroutines** | 2.1.21 / 1.10.2 | Apache‑2.0 | Android‑порт, `licenses/APACHE-2.0.txt` |
| **AndroidX: Core, Activity, Lifecycle, Compose, Material3, Material Icons Extended** | по BOM 2025.05.01 | Apache‑2.0 | UI и жизненный цикл Android; `licenses/APACHE-2.0.txt` |
| **Android Gradle Plugin / Gradle** | 8.11.1 / 8.14.3 | Apache‑2.0 | только сборка |
| **Robolectric** | 4.14.1 | MIT | JVM‑тесты Compose UI |
| **JUnit 4** | 4.13.2 | EPL‑1.0 | unit‑тесты |
| **org.json** | 20240303 | JSON License | зависимость unit‑тестов |

Android‑приложение использует системные API Android (`BluetoothGatt`, `BluetoothLeScanner`, `AudioRecord`, `AudioTrack`) и не включает в APK сторонние BLE/медиа‑библиотеки. Иконка для Android сгенерирована из того же макета Artisha Glow.

## Инструменты сборки

| Компонент | Версия | Лицензия |
|---|---|---|
| PyInstaller | 6.22.3 | GPL‑2.0+ с исключением для загрузчика; `licenses/PYINSTALLER-COPYING.txt` |
| pyinstaller-hooks-contrib | 2026.11 | см. `licenses/PYINSTALLER-HOOKS-LICENSE.txt` |
| Pillow | 13.0.0 | MIT‑CMU | используется только генератором иконки |
| pytest | 9.2.0 | MIT | тесты |

## Исследования протоколов

Протоколы и таблицы эффектов собраны из открытых исследований; код этих проектов в поставку не входит, но их выводы и названия эффектов использованы для совместимости:

- [bombpersons/lotus-lamp-rs](https://github.com/bombpersons/lotus-lamp-rs) — команды MELK‑OA10 (питание, цвет, яркость, скорость, 22 классических эффекта, Symphony‑узоры, микрофон), примеры кадров и таблица 234 узоров.
- [wotzlaff/lotus-lamp-web](https://github.com/wotzlaff/lotus-lamp-web) — описание протокола LotusLamp X, таблица Symphony‑режимов (источник `garland_patterns.json`, переведённая на русский), команды MELK‑OA10.
- [SplitterBlue/elkbledom07-protocol](https://github.com/SplitterBlue/elkbledom07-protocol) — варианты команды яркости MELK и их совместимость.
- [elkhayder/ELK_BLEDOM](https://github.com/elkhayder/ELK_BLEDOM) — кадры и семантика ELK‑BLE‑контроллеров.
- [wporter82/lotus-lamp-python](https://github.com/wporter82/lotus-lamp-python) — дополнительная документация MELK‑OA10.
- [8none1/elk-bledob](https://github.com/8none1/elk-bledob), [dave-code-ruiz/elkbledom](https://github.com/dave-code-ruiz/elkbledom) — варианты прошивок и команд.
- [FergusInLondon/ELK-BLEDOM](https://github.com/FergusInLondon/ELK-BLEDOM/blob/master/PROTCOL.md) — разбор платы классического ELK‑BLEDOM: нет микрофона и телеметрии напряжения.
- [mega067/ELK-BLEDOM](https://github.com/mega067/ELK-BLEDOM) — музыкальные режимы с микрофона телефона, а не контроллера.

Artisha Glow не связан с Artisha, ELK, MELK, LotusLamp X, Qt Group или авторами перечисленных проектов. Названия приведены только для указания совместимости.

## Лицензия Artisha Glow

Собственный код приложения распространяется по MIT License — см. [`LICENSE`](LICENSE).
