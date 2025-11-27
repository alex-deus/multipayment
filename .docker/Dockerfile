FROM python:3.11.5-slim-bullseye

ENV PYTHONDONTWRITEBYTECODE 1
ENV WORK_DIR "/application/src"
ENV USER payment
ENV GROUP payment

EXPOSE 5555
EXPOSE 8000

WORKDIR ${WORK_DIR}

RUN addgroup --system ${GROUP} &&\
    adduser --system --home ${WORK_DIR}/../user --ingroup ${GROUP} ${USER} --shell /bin/bash &&\
    chown -R ${USER}:${GROUP} ${WORK_DIR}/..

RUN apt update &&\
    apt install -y g++ &&\
    apt clean &&\
    apt autoclean &&\
    apt autoremove --yes &&\
    rm -rf /var/cache/apt/lists &&\
    rm -rf /var/lib/{apt,dpkg,cache,log}/

RUN pip install --no-cache-dir poetry &&\
    pip cache purge &&\
    poetry config virtualenvs.create false
ADD poetry.lock .
ADD pyproject.toml .
RUN poetry install --no-interaction --no-ansi --no-cache

COPY . .

ENTRYPOINT ["/application/src/docker-entrypoint.sh"]
