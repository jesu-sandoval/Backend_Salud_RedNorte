from ninja import Schema
from typing import Optional, Any

class PacienteSchema(Schema):
    nombre: str
    apellido: str
    rut: str

class PerfilMedicoSchema(Schema):
    id_usuario: int
    paciente: PacienteSchema
    ficha_medica: Any   