web: python manage.py migrate && python manage.py collectstatic --noinput && gunicorn config.wsgi --workers 1 --threads 4 --bind 0.0.0.0:$PORT
