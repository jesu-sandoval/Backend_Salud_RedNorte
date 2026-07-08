import os
import logging
import resend
from . import plantillas_correo

#configuracion de logging
logger = logging.getLogger(__name__)

#inicializar la clave de api de resend
api_key = os.getenv("RESEND_API_KEY")
test_email = os.getenv("TEST_EMAIL") or os.getenv("VITE_TEST_EMAIL")

if api_key:
    resend.api_key = api_key
else:
    logger.warning("resend api key no esta configurada en las variables de entorno")

def enviar_correo(destinatario, asunto, html, adjuntos=None):
    #envia un correo usando resend o lo simula si no hay clave de api
    if not api_key:
        logger.info(f"simulando envio de correo a: {destinatario} | asunto: {asunto}")
        return {"success": True, "simulated": True}

    #usar el correo de prueba si esta configurado
    destinatario_final = test_email if test_email else destinatario

    try:
        params = {
            "from": "Salud Red Norte <onboarding@resend.dev>",
            "to": [destinatario_final],
            "subject": asunto,
            "html": html
        }
        if adjuntos:
            params["attachments"] = adjuntos

        response = resend.Emails.send(params)
        return {"success": True, "data": response}
    except Exception as e:
        logger.error(f"error al enviar correo con resend: {str(e)}")
        raise e




def enviar_resumen_atencion(datos_cita, medicamentos, tiene_receta, firma_base64=None, imagen_receta=None):
    #genera la plantilla y envia el correo con el resumen de la cita medica
    html = plantillas_correo.generar_html_atencion(datos_cita, medicamentos, tiene_receta, firma_base64, imagen_receta)
    
    adjuntos = None
    if imagen_receta and "," in imagen_receta:
        #extrae la parte base64 de la URI de datos
        base64_data = imagen_receta.split(",")[1]
        adjuntos = [
            {
                "filename": "receta_medica.png",
                "content": base64_data
            }
        ]

    destinatario = datos_cita.get("email_contacto") or ""
    return enviar_correo(
        destinatario=destinatario,
        asunto="Resumen de Atencion Medica - Salud Red Norte",
        html=html,
        adjuntos=adjuntos
    )

def enviar_confirmacion_reserva(datos):
    #envia el correo de confirmacion de reserva de cita
    html = plantillas_correo.generar_html_confirmacion_reserva(datos)
    destinatario = datos.get("email_contacto") or ""
    return enviar_correo(
        destinatario=destinatario,
        asunto="Confirmacion de Cita - Salud Red Norte",
        html=html
    )





def enviar_cancelacion_cita(datos, cancelado_por_admin=False):
    #envia el correo de cancelacion de cita
    html = plantillas_correo.generar_html_cancelacion_cita(datos, cancelado_por_admin)
    destinatario = datos.get("email_contacto") or ""
    return enviar_correo(
        destinatario=destinatario,
        asunto="Cita Cancelada - Salud Red Norte",
        html=html
    )

def enviar_asignacion_lista_espera(datos):
    #envia el correo de asignacion desde la lista de espera
    html = plantillas_correo.generar_html_asignacion_lista_espera(datos)
    destinatario = datos.get("email_contacto") or ""
    return enviar_correo(
        destinatario=destinatario,
        asunto="Cita Asignada (Lista de Espera) - Salud Red Norte",
        html=html
    )




def enviar_respuesta_contacto(datos):
    #envia el correo con la respuesta al mensaje de contacto
    html = plantillas_correo.generar_html_respuesta_contacto(datos)
    destinatario = datos.get("email") or ""
    return enviar_correo(
        destinatario=destinatario,
        asunto="Respuesta a tu Consulta - Salud Red Norte",
        html=html
    )
