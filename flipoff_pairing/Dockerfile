ARG BUILD_FROM=ghcr.io/home-assistant/amd64-base:3.21
FROM ${BUILD_FROM}

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /opt/flipoff

RUN apk add --no-cache python3 py3-pip

COPY requirements.txt ./requirements.txt
RUN pip3 install --no-cache-dir -r requirements.txt --break-system-packages

COPY app ./app
COPY run.sh ./run.sh

RUN chmod +x /opt/flipoff/run.sh

CMD [ "/opt/flipoff/run.sh" ]
