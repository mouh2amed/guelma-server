FROM python:3.13-alpine
RUN apk add --no-cache tzdata
WORKDIR /app
COPY app.py sports.py ./
COPY static ./static
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8090
HEALTHCHECK --interval=60s --timeout=5s CMD wget -qO /dev/null http://127.0.0.1:8090/api/status || exit 1
CMD ["python", "app.py"]
