#!/bin/sh
set -eu
export DJANGO_DEBUG=0 DB_ENGINE=postgres
: "${DJANGO_SECRET_KEY:?Set DJANGO_SECRET_KEY in Vercel}"
: "${DATABASE_URL:?Set DATABASE_URL in Vercel}"
echo "Training demo model"
python -m ml.generate
python -m ml.train
echo "Preparing Django migrations"
python manage.py makemigrations core --noinput
if [ "${VERCEL_ENV:-}" != "production" ] && [ "${ALLOW_ISOLATED_PREVIEW_DB:-0}" != "1" ]; then
  echo "Use a production deployment or an isolated preview database."
  exit 1
fi
echo "Applying Django migrations"
python manage.py migrate --noinput
python manage.py bootstrap_admin
python manage.py collectstatic --noinput
echo "Build completed"
