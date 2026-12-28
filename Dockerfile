FROM python:3.12-slim-bookworm

WORKDIR /usr/src/app 

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN pip install --upgrade pip
COPY ./requirements.txt ./requirements-prod.txt .
RUN pip install -r requirements-prod.txt

COPY . .

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "wsgi:app"]
