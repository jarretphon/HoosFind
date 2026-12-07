FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --system hoosfind \
    && mkdir /app/instance \
    && chown hoosfind /app/instance

COPY app ./app
ENV PYTHONDONTWRITEBYTECODE=1
USER hoosfind

CMD ["waitress-serve", "--listen=0.0.0.0:8000", "--call", "app:create_app"]
