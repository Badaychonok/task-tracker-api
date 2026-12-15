#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate
python manage.py createsuperuser --noinput || true

if [ -n "$DEMO_PASSWORD" ]; then
    python manage.py seed_demo --password "$DEMO_PASSWORD"
fi
