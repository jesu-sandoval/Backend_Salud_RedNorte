import os
import json
import logging
import redis

#inicializar logger
logger = logging.getLogger(__name__)

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))

class RedisCache:
    def __init__(self):
        try:
            self.client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                db=REDIS_DB,
                socket_timeout=2.0,
                decode_responses=True
            )
            #probar conexion
            self.client.ping()
            #limpiar cache al iniciar para evitar estados corruptos
            self.client.flushdb()
            self.enabled = True
            logger.info("conexion exitosa a redis")
        except Exception as e:
            self.client = None
            self.enabled = False
            logger.warning(f"no se pudo conectar a redis: {e}")

    def get(self, key: str):
        if not self.enabled or not self.client:
            return None
        try:
            val = self.client.get(key)
            if val:
                return json.loads(val)
        except Exception as e:
            logger.error(f"error al leer de redis: {e}")
        return None

    def set(self, key: str, value, expire_seconds: int = 300):
        if not self.enabled or not self.client:
            return False
        try:
            self.client.set(
                name=key,
                value=json.dumps(value),
                ex=expire_seconds
            )
            return True
        except Exception as e:
            logger.error(f"error al escribir en redis: {e}")
        return False

    def clear_pattern(self, pattern: str):
        if not self.enabled or not self.client:
            return False
        try:
            keys = self.client.keys(pattern)
            if keys:
                self.client.delete(*keys)
            return True
        except Exception as e:
            logger.error(f"error al limpiar patron de redis: {e}")
        return False

    def delete(self, key: str):
        if not self.enabled or not self.client:
            return False
        try:
            self.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"error al eliminar clave de redis: {e}")
        return False

#instancia global
cache = RedisCache()
