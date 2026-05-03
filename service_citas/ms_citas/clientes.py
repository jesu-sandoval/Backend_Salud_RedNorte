import httpx
import os
import asyncio
from datetime import date, datetime
from dotenv import load_dotenv

load_dotenv()

#Urls definidas en entorno
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL")
FICHA_SERVICE_URL = os.getenv("FICHA_SERVICE_URL")

async def get_patient_age(paciente_id: int, token: str) -> int:
    """
    Llama a ms_auth para obtener la fecha de nacimiento y calcular la edad.
    """
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {} 
            response = await client.get(f"{AUTH_SERVICE_URL}{paciente_id}/", headers=headers, timeout=2.0)
            if response.status_code == 200:
                data = response.json()
                fecha_nac_str = data.get('fecha_nacimiento')
                if fecha_nac_str:
                    #calcular edad
                    fecha_nac = datetime.strptime(fecha_nac_str, "%Y-%m-%d").date()
                    today = date.today()
                    age = today.year - fecha_nac.year - ((today.month, today.day) < (fecha_nac.month, fecha_nac.day))
                    return age
            return 0
        except Exception as e:
            print(f"Error fetching age from auth: {e}")
            return 0

async def get_patient_peso_riesgo(paciente_id: int, token: str) -> int:
    """
    Llama a ms_ficha para obtener el peso_riesgo total de sus enfermedades.
    """
    async with httpx.AsyncClient() as client:
        try:
            headers = {"Authorization": token} if token else {} 
            response = await client.get(f"{FICHA_SERVICE_URL}?usuario_id={paciente_id}", headers=headers, timeout=2.0)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) > 0:
                    ficha = data[0]
                elif isinstance(data, dict):
                    ficha = data
                else:
                    return 0

                enfermedades = ficha.get('enfermedades', [])
                #sumar el peso de riesgo de todas las enfermedades  
                peso_total = sum(enf.get('peso_riesgo', 0) for enf in enfermedades)
                return peso_total
            return 0
        except Exception as e:
            print(f"Error fetching peso_riesgo from ficha: {e}")
            return 0
