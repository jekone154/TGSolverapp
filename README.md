# TGSolver Mobile

Android-приложение на [Kivy](https://kivy.org), повторяющее возможности
консольного `TGSolver.py`: вход в аккаунт, группы/каналы, личные сообщения,
отправка с фото/видео, упоминание юзернейма, антипин, управление сессиями,
смена аккаунта.

Вся Telegram-логика лежит в `telethon_service.py` (тот же Telethon, что и в
консольной версии). Интерфейс — в `main.py` (Kivy, 8 экранов).

Я **не могу собрать .apk прямо в этом чате** — для этого нужен Android SDK,
NDK и Gradle, которых здесь нет. Но сам проект готов к сборке тремя
способами — выберите любой.

---

## Способ 1 — GitHub Actions (проще всего, ничего ставить не нужно)

1. Создайте новый репозиторий на GitHub и загрузите туда все файлы из этой
   папки (включая скрытую папку `.github`).
2. Откройте вкладку **Actions** в репозитории → workflow **Build APK** →
   **Run workflow**.
3. Подождите 10–15 минут (первая сборка самая долгая — Buildozer качает
   Android SDK/NDK).
4. Когда сборка позеленеет, зайдите в неё → внизу раздел **Artifacts** →
   скачайте `tgsolver-apk` — это и есть готовый `.apk`.
5. Перенесите файл на телефон и установите (разрешите установку из
   неизвестных источников, если попросит).

Ничего локально ставить не нужно — всё собирается на серверах GitHub.

---

## Способ 2 — Buildozer в Termux (на самом телефоне)

Долго и не всегда гладко из-за ограничений Termux, но без компьютера:

```bash
pkg update && pkg upgrade
pkg install python git build-essential libffi openssl zip unzip
pip install --upgrade buildozer cython
cd tgsolver_app
buildozer android debug
```

Готовый файл появится в `bin/tgsolver-1.0-arm64-v8a-debug.apk`.

---

## Способ 3 — Buildozer на компьютере (Linux / WSL)

Buildozer работает только на Linux (или WSL на Windows), собирать APK
отсюда на macOS/Windows напрямую нельзя.

```bash
sudo apt update
sudo apt install -y python3-pip build-essential git python3-dev \
    ffmpeg libsdl2-dev libsdl2-image-dev libsdl2-mixer-dev libsdl2-ttf-dev \
    libportmidi-dev libswscale-dev libavformat-dev libavcodec-dev zlib1g-dev
pip3 install --upgrade buildozer cython
cd tgsolver_app
buildozer android debug
```

Также можно собирать через **Claude Code** или **Claude Cowork** на своём
компьютере — там есть полноценный доступ к терминалу и этим инструментам.

---

## Структура проекта

```
tgsolver_app/
├── main.py               — интерфейс (Kivy), 8 экранов
├── telethon_service.py   — вся Telegram-логика (Telethon)
├── buildozer.spec        — конфиг сборки APK
├── icon.png              — иконка приложения
├── .github/workflows/build.yml  — автосборка через GitHub Actions
└── README.md             — этот файл
```

## Экраны

| Экран | Файл/класс | Что делает |
|---|---|---|
| Вход | `LoginScreen` | API ID/Hash/телефон, первый запуск |
| Код | `CodeScreen` | код подтверждения + пароль 2FA |
| Дашборд | `DashboardScreen` | группы/ЛС, настройки, сессии, смена аккаунта |
| Список чатов | `ChatListScreen` | группы/каналы или личные сообщения, поиск |
| Чат | `ChatScreen` | отправка сообщений, бейджи активных настроек |
| Настройки | `SettingsScreen` | фото, видео, упоминание, антипин |
| Сессии | `SessionsScreen` | список и кик других сессий |
| Смена аккаунта | `ChangeAccountScreen` | выход и вход под другим номером |

## Если что-то не собралось

Buildozer капризен к версиям Android SDK/NDK и системным библиотекам —
это нормально, с этим сталкиваются почти все новички. Если сборка упадёт
с ошибкой — скопируйте текст ошибки из лога (`Actions` → сборка → последние
строки) и пришлите мне, разберёмся вместе.
