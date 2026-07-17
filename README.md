# tubes-pengkom-1
Tugas Besar Pengenalan Komputasi 1: Algoritma dan Pemrograman

Penggunaan teknik-teknik *computational thinking* (*decomposition, abstraction, pattern recognition,* dan *algorithm design*) pada aplikasi *chatbot* [chatbiz.id](https://www.chatbiz.id/en/)

## Command Line Interface
```
python cli.py
```

![cl-interface](https://raw.githubusercontent.com/faizath/tubes-pengkom-1/master/cl-interface.gif)

## Telegram Bot & Analytics Dashboard
### Overview
Telegram Bot

![telegram-bot](https://raw.githubusercontent.com/faizath/tubes-pengkom-1/master/telegram-bot.png)

Analytics Dashboard

![analytics-dashboard](https://raw.githubusercontent.com/faizath/tubes-pengkom-1/master/analytics-dashboard.png)

### Installation
Deployment through caprover
```
git clone https://github.com/faizath/tubes-pengkom-1.git
cd tubes-pengkom-1
caprover deploy -b master
```

Manual deployment

Dependencies are managed with [PDM](https://pdm-project.org/) (`pyproject.toml` + `pdm.lock`), on Python 3.13.
```
git clone https://github.com/faizath/tubes-pengkom-1.git
cd tubes-pengkom-1
pdm install
pdm run python manage.py migrate
pdm run python manage.py runserver
```

### Configuration

| Env var | Default | Notes |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | *(none)* | Required whenever `DJANGO_DEBUG` is off. With debug on, a random key is generated per start, so sessions reset on restart. |
| `DJANGO_DEBUG` | `false` | Accepts `1`/`true`/`yes`/`on`. Never enable it in production. |

Generate a secret key with:
```
pdm run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Set both in your CapRover app's environment. With debug off, static files are served by whitenoise from a manifest, so `collectstatic` must run before the server starts — `runserver.sh` already does this.

The Telegram bot polls in its own process, so start it alongside the web server:
```
pdm run python manage.py runbot
```
It needs a `ChatbotUser` row with `username='admin'` and a `telegram_token` set; without one it exits with an error.

### Demonstration
[Demonstration Video](https://faizath.github.io/?q=VTJGc2RHVmtYMStVOWhVK1JkN2I1VHF4aHZFN2p1em1HRHVwTzRmUGgyQWhMWGZ1RzlobXBHdit1SWhWejZGaDl0bEpNdWNtVk1qY0NMeWVsMjFQaXc9PQ%3D%3D&k=bSNrYm5zMzlwYmUmITImRFpebjJIISR3eFdFZyFmXm5eekEyRllUQkNRcGk1KjlhXmpNU1JAOSo4IyMlUDJkN3dmWmJIOFJhY2I4eHQjTjJ1QmNZRnVkOFdueW92I3ZhcmZHIWd1dmhGRGJoTnZAMnVWcTkhOXokeWNZKkJXJCM%3D)