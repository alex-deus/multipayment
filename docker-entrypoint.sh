#!/usr/bin/env bash

args=("$@")

case "${1}" in
    "bash")
        shift
        exec bash -c "${args[@]:1}"
        ;;
    "wait")
        exec bash -c "while true; do sleep 20; done"
        ;;
    "debug")
        exec python manage.py runserver 0.0.0.0:8000
        ;;
    "migrate")
        exec python manage.py migrate
        ;;
    "run-web")
            exec gunicorn project.wsgi:application \
              --workers ${GUNICORN_WORKERS:-20} \
              --log-level=${GUNICORN_LOG_LEVEL:-info} \
              --bind=${GUNICORN_BIND:-0.0.0.0:8000} \
              --timeout ${GUNICORN_TIMEOUT:-45}
              --keep-alive ${GUNICORN_KEEP_ALIVE:-20}
              --log-config gunicorn_log.conf
            ;;
    "run-beat")
        exec celery -A project beat -l ${CELERY_LOG_LEVE:-info} -S django
        ;;
    "run-worker")
        exec celery -A project worker -l ${CELERY_LOG_LEVE:-info} --autoscale=12,6
        ;;
    "run-flower")
        exec celery -A project flower -l INFO --url_prefix=flower
        ;;
esac
