#!/bin/sh
set -eu
: "${DJANGO_SECRET_KEY:?Set DJANGO_SECRET_KEY}"
export DJANGO_DEBUG=0
export DB_ENGINE="${DB_ENGINE:-mysql}"
case "$DB_ENGINE" in
  postgres) : "${DATABASE_URL:?Set PostgreSQL DATABASE_URL}" ;;
  mysql)
    : "${DB_HOST:?Set MySQL DB_HOST}"
    : "${DB_NAME:?Set MySQL DB_NAME}"
    : "${DB_USER:?Set MySQL DB_USER}"
    : "${DB_PASSWORD:?Set MySQL DB_PASSWORD}"
    ;;
  *) echo "Unsupported cloud database engine"; exit 1 ;;
esac
attempt=0
until python manage.py migrate --noinput; do
  attempt=$((attempt+1))
  if [ "$attempt" -ge 6 ]; then exit 1; fi
  sleep 5
done
python manage.py seed_semesters
python manage.py bootstrap_admin
exec gunicorn edupredict.wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 1 --threads 2 --timeout 120
