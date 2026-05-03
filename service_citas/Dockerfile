FROM python:3.12-slim

WORKDIR /app
#instalar dependencias del sistema si fueran necesarias
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
#exponer el puerto
EXPOSE 8003
CMD ["python", "manage.py", "runserver", "0.0.0.0:8003"]
