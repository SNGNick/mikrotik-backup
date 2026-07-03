# MikroTik Backup

> 🚀 Автоматическое резервное копирование конфигураций MikroTik с поддержкой многопоточности, Git для контроля изменений настроек роутеров и уведомления в Telegram.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![RouterOS](https://img.shields.io/badge/MikroTik-RouterOS-orange.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## Содержание

* [Описание](#описание)
* [Возможности](#возможности)
* [Структура проекта](#структура-проекта)
* [Требования](#требования)
* [Установка](#установка)
* [Настройка](#настройка)
* [Формат конфигурационных файлов](#формат-конфигурационных-файлов)
* [Запуск](#запуск)
* [Логирование](#логирование)
* [Git](#git)
* [Telegram](#telegram)
* [Автоматический запуск](#автоматический-запуск)
* [Создание SSH-ключей](#создание-ssh-ключей)
* [Безопасность](#безопасность)
* [Устранение проблем](#устранение-проблем)
* [Используемые библиотеки](#используемые-библиотеки)
* [Лицензия](#лицензия)

---

# Описание

**MikroTik Backup** — это Python-скрипт для автоматического резервного копирования конфигураций маршрутизаторов MikroTik по SSH.

Скрипт умеет:

* подключаться к нескольким маршрутизаторам одновременно;
* использовать пароль или SSH-ключ;
* сохранять экспорт конфигурации в формате `.rsc`;
* автоматически публиковать изменения в Git;
* отправлять уведомления в Telegram;
* вести журнал работы.

Все секреты (пароли, логины, токены) хранятся в файле `.env`, поэтому они не попадают в репозиторий.

---

# Возможности

* Поддержка RouterOS через SSH
* Многопоточное резервное копирование
* Авторизация по паролю
* Авторизация по SSH-ключу
* Поддержка нескольких наборов учетных данных
* Автоматическое создание каталогов
* Хранение секретов в `.env`
* Git Commit и Push
* Telegram-уведомления
* Подробное логирование
* Простая настройка через YAML

---

# Структура проекта

```text
.
├── backup.py
├── config.yaml
├── routers.yaml
├── credentials.yaml
├── requirements.txt
├── .env
├── backups/
│   ├── Router-1/
│   │   └── export.rsc
│   └── Router-2/
├── logs/
│   └── backup.log
└── README.md
```

---

# Требования

* Python 3.10+
* Git
* SSH-доступ к маршрутизаторам
* RouterOS 6.x или 7.x

---

# Установка

Клонировать репозиторий:

```bash
git clone https://github.com/SNGNick/mikrotik-backup.git
cd mikrotik-backup
```

Создать виртуальное окружение:

### Windows

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Установить зависимости:

```bash
pip install -r requirements.txt
```

---

# Настройка

## Файл `.env`

```env
cp env.example .env
```

```env
ROUTER_ADMIN=admin
ROUTER_PASSWORD=StrongPassword

SSH_USER=backup
SSH_KEY=/home/user/.ssh/id_ed25519

TELEGRAM_TOKEN=123456:ABCDEF...
TELEGRAM_CHAT_ID=123456789
```

---

# Формат конфигурационных файлов

## config.yaml

```yaml
backup:
  directory: backups
  export_command: export compact

workers: 5

logging:
  level: INFO
  file: logs/backup.log

git:
  enabled: true
  remote: origin
  branch: main
  commit_message: Automatic MikroTik backup
```

---

## routers.yaml

```yaml
routers:

  - name: Office
    host: 192.168.88.1
    device_type: mikrotik_routeros
    credentials: office

  - name: Branch
    host: 192.168.10.1
    device_type: mikrotik_routeros
    credentials: branch
```

---

## credentials.yaml

Авторизация по паролю:

```yaml
credentials:

  office:
    auth: password
    username_env: ROUTER_ADMIN
    password_env: ROUTER_PASSWORD
```

Авторизация по SSH-ключу:

```yaml
credentials:

  branch:
    auth: key
    username_env: SSH_USER
    key_env: SSH_KEY
```

---

# Запуск

Ручной запуск:

```bash
python backup.py
```

После выполнения получится примерно такая структура:

```text
backups/

├── Office/
│   └── export.rsc

├── Branch/
│   └── export.rsc
```

---

# Логирование

Пример журнала:

```text
2026-07-03 21:11:01 INFO Connecting to 192.168.88.1
2026-07-03 21:11:02 INFO Saved backups/Office/export.rsc
2026-07-03 21:11:05 INFO Git updated
2026-07-03 21:11:05 INFO MikroTik backup done: OK=2, FAIL=0
```

---

# Git

При включенной настройке

```yaml
git:
  enabled: true
```

скрипт автоматически выполняет:

```bash
git add .
git commit -m "Automatic MikroTik backup"
git push origin main
```

Если изменений нет, публикация пропускается.

---

# Telegram

После успешного завершения отправляется сообщение:

```text
MikroTik backup done: OK=10, FAIL=1
```

Если токен или Chat ID отсутствуют, резервное копирование продолжается без уведомления.

---

# Автоматический запуск

## Windows Task Scheduler

Создать задачу:

```
Program:
python.exe

Arguments:
backup.py

Start in:
C:\Projects\mikrotik-backup
```

Периодичность:

* ежедневно;
* ежечасно;
* каждые 30 минут.

---

## Linux Cron

```cron
0 3 * * * cd /opt/mikrotik-backup && /opt/mikrotik-backup/.venv/bin/python backup.py
```

Запуск ежедневно в 03:00.

---

## systemd

`/etc/systemd/system/mikrotik-backup.service`

```ini
[Unit]
Description=MikroTik Backup

[Service]
Type=oneshot
WorkingDirectory=/opt/mikrotik-backup
ExecStart=/opt/mikrotik-backup/.venv/bin/python backup.py
```

Таймер:

```ini
[Unit]
Description=Daily MikroTik Backup

[Timer]
OnCalendar=*-*-* 03:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

---

# Создание SSH-ключей

Создать ключ:
### Linux
```bash
ssh-keygen -t ed25519 -f ~/.ssh/office_ed25519
```
### Windows PowerShell
```PowerShell
ssh-keygen -t ed25519 -f $env:USERPROFILE\.ssh\office_ed25519
```
Скопировать публичный ключ на RouterOS.
### На MikroTik копируется только
```
office_ed25519.pub
```

Пример настройки пользователя:

```text
/user add name=backup group=full
/user ssh-keys import user=backup public-key-file=office_ed25519.pub
```

---

# Безопасность

Рекомендуется:

* не хранить пароли в YAML;
* добавить `.env` в `.gitignore`;
* использовать SSH-ключи вместо паролей;
* выполнять резервное копирование от отдельного пользователя;
* ограничить доступ по IP к SSH.

Пример `.gitignore`:

```gitignore
.env
__pycache__/
*.pyc
logs/
```

---

# Устранение проблем

## `ModuleNotFoundError`

Установите зависимости:

```bash
pip install -r requirements.txt
```

---

## SSH Timeout

Проверьте:

* доступность устройства;
* порт SSH;
* Firewall;
* IP-адрес.

---

## Authentication Failed

Проверьте:

* логин;
* пароль;
* SSH-ключ;
* настройки пользователя RouterOS.

---

## Telegram не отправляет сообщения

Проверьте:

* TELEGRAM_TOKEN
* TELEGRAM_CHAT_ID
* доступ в Интернет
* что бот добавлен в чат

---

## Git Push не работает

Проверьте:

```bash
git status
git remote -v
git push
```

---

# Используемые библиотеки

| Библиотека         | Назначение                 |
| ------------------ | -------------------------- |
| netmiko            | SSH-подключение к MikroTik |
| requests           | Telegram API               |
| python-dotenv      | Загрузка `.env`            |
| PyYAML             | Чтение YAML                |
| concurrent.futures | Многопоточность            |
| pathlib            | Работа с путями            |
| logging            | Журналирование             |

---

# requirements.txt

```text
netmiko
requests
PyYAML
python-dotenv
```

---

# Лицензия

MIT License

Проект можно свободно использовать, изменять и распространять с сохранением уведомления об авторских правах.

---

Если проект оказался полезен, поставьте ⭐ репозиторию на GitHub."# mikrotik-backup" 
