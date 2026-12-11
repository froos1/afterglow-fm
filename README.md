# AFTERGLOW FM

<p align="center">
  <img src="assets/los_angeles_night.jpg" alt="AFTERGLOW FM — dark neon Los Angeles night banner" width="100%">
</p>

<p align="center">
  <strong>Локальный desktop-музыкальный плеер в эстетике ночного Лос-Анджелеса, VHS и synthwave.</strong>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-9b82a8">
  <img alt="UI" src="https://img.shields.io/badge/UI-PySide6-9b6588">
  <img alt="Platform" src="https://img.shields.io/badge/Platform-Windows%20%7C%20Desktop-392c46">
  <img alt="Release" src="https://img.shields.io/badge/Release-v1.0.6-b96580">
</p>

AFTERGLOW FM — персональный музыкальный плеер для локальной коллекции. Музыка остаётся на компьютере: приложение не загружает аудиофайлы на сервер.

## Возможности

- Импорт и воспроизведение локальных MP3, WAV, FLAC, M4A, AAC и OGG (в зависимости от поддержки декодером).
- Локальная библиотека, поиск, плейлисты и избранное.
- Автоматический переход к следующему треку, Shuffle, Repeat All и Repeat One.
- Обложки и теги из музыкальных файлов.
- 5-полосный DSP-эквалайзер и эффекты SPACE, WARMTH и WIDTH.
- Сохранение пользовательских EQ-пресетов.
- Живой аудиоспектр.
- Настраиваемый фон: собственные изображения, zoom, pan, VHS flicker и glitch.
- Тёмная палитра с ретро-неоновыми акцентами.
- Встроенный Update Center с проверкой GitHub Releases и SHA-256 верификацией установщика.

## Установка для Windows

Скачай `AFTERGLOW-FM-Setup-1.0.6.exe` из [GitHub Releases](https://github.com/froos1/afterglow-fm/releases/tag/v1.0.6), запусти установщик и следуй подсказкам.

Установщик включает Python-приложение и его зависимости; отдельная установка Python для обычного запуска не нужна.

> Сборка не подписана цифровым сертификатом. При первом запуске Windows может показать предупреждение SmartScreen об неизвестном издателе.

## Обновление из приложения

Открой `SOFTWARE UPDATES` в боковой панели. Update Center проверяет последний стабильный GitHub Release, загружает Windows-установщик и сверяет его SHA-256 с файлом контрольной суммы из релиза. После подтверждения запускается Inno Setup для обновления приложения на месте; локальная база и настройки находятся вне каталога установки.

**Доступность обновлений:** Update Center использует публичный GitHub Releases API без встроенного токена. Репозиторий с релизами должен быть публичным. Для приватного репозитория GitHub возвращает 404 без авторизации; не встраивайте личный токен в приложение. Можно использовать отдельный публичный репозиторий только для установщиков/релизов и указать его в `updater.py` (`UPDATE_REPOSITORY`).

## Запуск из исходников

### Требования

- Python 3.10+
- Windows, macOS или Linux с совместимым аудиоустройством и мультимедийными кодеками.
- Зависимости из `requirements.txt`.

### Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Если PowerShell блокирует активацию окружения:

```powershell
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\pip.exe install -r requirements.txt
.venv\Scripts\python.exe main.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Сборка Windows Setup.exe

В репозитории есть:
- `AFTERGLOW_FM.spec` — конфигурация PyInstaller;
- `installer/AFTERGLOW_FM.iss` — скрипт Inno Setup;
- `build_windows.ps1` — локальная сборка;
- `.github/workflows/build-windows-installer.yml` — сборка на Windows runner и прикрепление Setup.exe к существующему GitHub Release.

Подробная инструкция: [WINDOWS_INSTALLER.md](WINDOWS_INSTALLER.md). Для переноса старой локальной медиатеки и обложек есть `migrate_library.py`.

## Данные и конфиденциальность

- Аудиофайлы читаются с локального диска и не загружаются в интернет.
- В режиме разработки `afterglow_library.db` хранится рядом с исходниками.
- В установленной Windows-версии база и извлечённые обложки хранятся в пользовательском `AppDataLocation`, отдельно от файлов программы.
- Пользовательские фоны и настройки хранятся в локальном каталоге данных приложения.
- Не добавляйте в Git базу данных, личную музыку, пользовательские картинки, токены, пароли или файлы ключей.
- `.gitignore` исключает типовые локальные данные, но он не удаляет файлы, которые уже были закоммичены ранее. Перед каждым push проверяйте `git status`.

## Проверки безопасности

GitHub Actions выполняет:
- компиляционную проверку Python-файлов (`compileall`);
- аудит известных уязвимостей зависимостей из `requirements.txt` с помощью `pip-audit`;
- Windows-сборку установщика по ручному запуску workflow.

Dependabot проверяет обновления Python-зависимостей и GitHub Actions. Эти проверки помогают замечать известные проблемы, но не заменяют полноценный аудит безопасности.

## Скриншоты

Добавляй только реальные скриншоты запущенного приложения в `docs/screenshots/`, затем встраивай их сюда относительными Markdown-ссылками.

## Лицензия

Лицензия проекта пока не добавлена. До выбора лицензии не следует считать код разрешённым для свободного повторного использования или распространения.
