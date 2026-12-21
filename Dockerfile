
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /ask_brains

COPY ask_brains/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY ask_brains/ .

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
