lint:
	pre-commit run --all-files

update-isort:
	seed-isort-config

cp:
	rsync -avz \
 		--exclude 'tmp' \
 		--exclude '.env' \
 		--exclude '.idea' \
 		--exclude '.DS_Store' \
 		--exclude '.git' \
 		--exclude '*.pyc' \
 		--exclude '__pycache__' \
 		--exclude 'data' \
 		--exclude 'media' \
 		--exclude 'settings_local.py' \
 		--exclude 'bandit-report.html' \
 		. mp_d:/opt/back/

deploy:
	ssh mp_d 'cd /opt/back ; docker-compose -f .docker/docker-compose.yml up -d --build -t 0'
	ssh mp_d 'cd /opt/back ; docker-compose -f .docker/docker-compose.services.yml restart nginx -t 0'

migrate:
	ssh mp_d 'cd /opt/back ; docker-compose -f .docker/docker-compose.yml exec back bash -c "./manage.py migrate"'
