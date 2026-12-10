FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY website /app/website
ENV WEBSITE_DIR=/app/website
ENV DEBUG=true
EXPOSE 8080
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py bootstrap_admin && exec gunicorn maison.wsgi:application --bind 0.0.0.0:8080 --workers ${WEB_CONCURRENCY:-3} --threads ${GUNICORN_THREADS:-4} --worker-class gthread --timeout 60"]
