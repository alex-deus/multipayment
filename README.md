# Deploy
## Dev
- create virtual env via pyenv or raw virtualenv and install poetry:
```shell
pyenv virtualenv 3.11.1 altdev_multipayment_back
pip install -U pip
pip install poetry
```
- install dependencies: `poetry install`
- set envs
  - in IDE:
    `DEBUG=on;CELERY_ALWAYS_EAGER=on;DB_DSN=postgres://user:pass@localhost:5432/main;SECRET_KEY=1;BASE_URL=http://localhost:8000;ROLE=dev;BRANCH=local;COMMIT=local;REDIS_DSN=redis://localhost:6379`
  - in terminal:
    ```shell
    export DEBUG=on
    export CELERY_ALWAYS_EAGER=on
    export DB_DSN=postgres://user:pass@localhost:5432/main
    export SECRET_KEY=1
    export BASE_URL=http://localhost:8000
    export ROLE=dev
    export BRANCH=local
    export COMMIT=local
    export REDIS_DSN=redis://localhost:6379
    ```
- run PG & Redis: `docker-compose -f .docker/docker-compose.services.yml up -d pg redis`
- apply migrations: `./manage.py migrate` 
- create user *admin* with password *admin*: `./manage.py create_super_user` 
- run WEB server: `./manage.py runserver` 
- open [localhost:8000/admin/](http://localhost:8000/admin/) and login

## Docker
```shell
docekr-compose -f .docker/docker-compose.services.yml up -d
docekr-compose -f .docker/docker-compose.yml up -d
docekr-compose -f .docker/docker-compose.yml exec back bach -c "./manage.py collectstatic --noinput" 
docekr-compose -f .docker/docker-compose.yml exec back bach -c "./manage.py migrate" 
docekr-compose -f .docker/docker-compose.yml exec back bach -c "./manage.py create_super_user" 
```