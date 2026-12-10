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
  <img alt="Status" src="https://img.shields.io/badge/Status-Personal%20Project-b96580">
</p>

AFTERGLOW FM — персональный музыкальный плеер для локальной коллекции. Музыка остаётся на компьютере: приложение не загружает аудиофайлы на сервер.

## Возможности

- Импорт и воспроизведение локальных MP3, WAV, FLAC, M4A, AAC и OGG (в зависимости от поддержки декодером).
- Локальная библиотека, поиск, плейлисты и избранное.
- Обложки и теги из музыкальных файлов.
- 5-полосный DSP-эквалайзер и эффекты SPACE, WARMTH и WIDTH.
- Сохранение пользовательских EQ-пресетов.
- Живой аудиоспектр.
- Настраиваемый фон: собственные изображения, zoom, pan, VHS flicker и glitch.
- Тёмная палитра с ретро-неоновыми акцентами.

## Скриншоты

В репозитории есть стандартный баннер. Настоящие скриншоты работающего приложения можно добавить в `docs/screenshots/` и вставить сюда, например:

```markdown
![Главное окно AFTERGLOW FM](docs/screenshots/main-window.png)
```

Не используйте концепт-арт как скриншот реального интерфейса.

## Требования

- Python 3.10+
- Windows, macOS или Linux с совместимым аудиоустройством и мультимедийными кодеками.
- Зависимости из `requirements.txt`.

## Установка на Windows

Открой папку проекта в VS Code и выполни в PowerShell:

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

## macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Данные и конфиденциальность

- Аудиофайлы читаются с локального диска и не загружаются в интернет.
- `afterglow_library.db` хранит локальную библиотеку, пользовательские плейлисты и EQ-пресеты. В базе могут находиться абсолютные пути к личным файлам.
- Обложки и пользовательские фоновые изображения являются локальными данными.
- Не добавляйте в Git базу данных, личную музыку, пользовательские картинки, токены, пароли или файлы ключей.
- `.gitignore` исключает типовые локальные данные, но он не удаляет файлы, которые уже были закоммичены ранее. Перед каждым push проверяйте `git status`.

## Проверка безопасности

GitHub Actions выполняет:
- компиляционную проверку Python-файлов (`compileall`);
- аудит известных уязвимостей зависимостей из `requirements.txt` с помощью `pip-audit`.

Dependabot проверяет обновления Python-зависимостей и GitHub Actions.

Эти проверки помогают замечать известные проблемы, но не заменяют полноценный аудит безопасности и ручную проверку изменений.

## Структура проекта

```text
afterglow-fm/
├── assets/
│   └── los_angeles_night.jpg
├── .github/
│   ├── dependabot.yml
│   └── workflows/
│       └── security.yml
├── audio_engine.py
├── database.py
├── dsp.py
├── main.py
├── metadata.py
├── requirements.txt
├── ui.py
├── widgets.py
├── SECURITY.md
└── README.md
```

## Лицензия

Лицензия пока не добавлена. До выбора лицензии не следует считать код разрешённым для свободного повторного использования или распространения.

## Разработка

Сообщения об ошибках и предложения можно оформлять через GitHub Issues. Не публикуйте в Issue личные аудиофайлы, базы данных, токены или другие приватные данные.
