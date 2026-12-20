FROM python:3.13-alpine
RUN apk add --no-cache tzdata ca-certificates
WORKDIR /app
COPY main.py migration.py strategy.py markets.py health.py puls_sync.py index.html ./
CMD ["python","-u","main.py"]
