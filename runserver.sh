#!/bin/sh
set -e

python manage.py migrate
python manage.py collectstatic --noinput

# The bot polls Telegram from its own process, so it must start outside
# gunicorn -- a worker per fork would mean a duplicate poller per worker.
python manage.py runbot &
BOT_PID=$!
trap 'kill $BOT_PID 2>/dev/null' EXIT

gunicorn chatbot.wsgi --bind=0.0.0.0:80
