FROM python:3.9-alpine3.13
LABEL maintainer="wiringconnection.com"

ENV PYTHONUNBUFFERED 1
ENV USER_ID=65536
ENV GROUP_ID=65536
ENV USER_NAME=app
ENV GROUP_NAME=appGroup

COPY ./requirements.txt /requirements.txt

RUN python -m venv /py && \
    /py/bin/pip install --upgrade pip && \
    /py/bin/pip install --upgrade "setuptools<58.0.0" && \
    apk add --update --no-cache postgresql-client && \
    apk add --update --no-cache --virtual .tmp-deps \
        build-base postgresql-dev musl-dev linux-headers && \
    /py/bin/pip install --no-cache-dir -r /requirements.txt && \
    apk del .tmp-deps

RUN addgroup -g $USER_ID $GROUP_NAME && \
    adduser --shell /sbin/nologin --disabled-password \
    --no-create-home --uid $USER_ID --ingroup $GROUP_NAME $USER_NAME

RUN mkdir -p /vol/web/static && \
    mkdir -p /vol/web/media && \
    chown -R app:appGroup /vol && \
    chmod -R 755 /vol

COPY ./scripts /scripts
RUN chmod -R +x /scripts

COPY ./app /app

WORKDIR /app
EXPOSE 8000

ENV PATH="/scripts:/py/bin:$PATH"

USER app

CMD ["run.sh"]
