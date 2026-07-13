FROM python:3.12-slim

WORKDIR /app

# Instalar dependencias del sistema, supervisor y redis
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    supervisor \
    redis-server \
    && rm -rf /var/lib/apt/lists/*

# Copiar todos los archivos del proyecto
COPY . .

# Instalar los requirements de TODOS los microservicios para unificarlos
# Si hay dependencias duplicadas, pip las maneja correctamente
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -r bff_web/requirements.txt \
    && pip install --no-cache-dir -r service_auth/requirements.txt \
    && pip install --no-cache-dir -r service_ficha/requirements.txt \
    && pip install --no-cache-dir -r service_citas/requirements.txt

# Copiar la configuración de supervisor
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# Exponer el puerto (Render usará la variable de entorno $PORT)
EXPOSE 8000

# Iniciar supervisor, que a su vez iniciará Redis y los 4 servidores de Django
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]
