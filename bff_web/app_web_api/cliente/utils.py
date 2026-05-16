import httpx
import os

#cliente global
_http_client = httpx.AsyncClient(timeout=float(os.getenv("DEFAULT_TIMEOUT", 10.0)))

def extract_results(data): #extrae resultados
    if isinstance(data, dict) and "results" in data:
        return data["results"]
    return data #fin extrae resultados

def get_token(request): #obtiene token
    return request.headers.get('Authorization') or (f"Bearer {request.COOKIES.get('access_token')}" if request.COOKIES.get('access_token') else None) #fin obtiene token

async def call_service(method, url, **kwargs): #llama servicio
    timeout = kwargs.pop('timeout', _http_client.timeout)
    try: #inicio try
        res = await _http_client.request(method, url, timeout=timeout, **kwargs)
        if 200 <= res.status_code < 300:
            return res.json() if res.content else {}
        return {"error": res.text, "status_code": res.status_code}
    except Exception as e: #error
        return {"error": str(e), "status_code": 500} #fin try
#fin llama servicio
