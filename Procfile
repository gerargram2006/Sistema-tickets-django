release: python manage.py migrate --noinput && python manage.py collectstatic --noinput && python manage.py datos_demo
web: gunicorn config.wsgi --workers 2 --threads 4 --bind 0.0.0.0:$PORT
