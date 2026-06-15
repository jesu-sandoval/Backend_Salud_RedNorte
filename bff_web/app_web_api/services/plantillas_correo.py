import datetime

#plantillas de correo electronico en html para salud red norte
#todas las plantillas estan en espanol y siguen el diseno del front

def generar_html_atencion(datos_cita, medicamentos, tiene_receta, firma_base64=None, imagen_receta=None):
    #si hay una imagen completa de la receta adjunta, se muestra directamente
    if imagen_receta:
        anio_actual = datetime.datetime.now().year
        return f"""
        <div style="font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto;">
          <h2 style="color: #0d6efd; text-align: center;">Salud Red Norte</h2>
          <p style="color: #333;">Estimado/a <strong>{datos_cita.get('paciente_nombre')}</strong>,</p>
          <p style="color: #333;">Adjunto a este correo encontrara su Receta Medica y Evolucion Clinica generada el {datos_cita.get('fecha')}.</p>
          <div style="text-align: center; margin-top: 30px;">
            <img src="{imagen_receta}" alt="Receta Medica" style="width: 100%; max-width: 800px; border: 1px solid #ddd; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.1);" />
          </div>
          <div style="margin-top: 40px; text-align: center; font-size: 12px; color: #999; border-top: 1px solid #eee; padding-top: 20px;">
            <p>Este es un documento emitido electronicamente por Salud Red Norte.</p>
            <p>© {anio_actual} Salud Red Norte. Todos los derechos reservados.</p>
          </div>
        </div>
        """

    medicamentos_html = ""
    if tiene_receta and medicamentos and len(medicamentos) > 0:
        items_html = ""
        for m in medicamentos:
            indicaciones = m.get('indicaciones', '')
            ind_html = f'<p style="margin: 5px 0 0 0; font-size: 13px; font-style: italic; color: #555;">Ind: {indicaciones}</p>' if indicaciones else ''
            items_html += f"""
            <div style="margin-bottom: 15px; padding-bottom: 10px; border-bottom: 1px dashed #ddd;">
              <h4 style="margin: 0; color: #0d6efd;">{m.get('nombre', '')} ({m.get('presentacion', '')})</h4>
              <p style="margin: 5px 0 0 0; font-size: 14px;"><strong>Dosis:</strong> {m.get('dosis', '')} | <strong>Frecuencia:</strong> {m.get('frecuencia', '')} | <strong>Duracion:</strong> {m.get('duracion', '')}</p>
              {ind_html}
            </div>
            """

        medicamentos_html = f"""
        <div style="margin-top: 30px; background: #f8f9fa; padding: 20px; border-radius: 8px; border-left: 4px solid #0d6efd;">
          <h3 style="color: #333; margin-top: 0;">Prescripcion Medica</h3>
          {items_html}
        </div>
        """

    firma_html = ""
    if tiene_receta and firma_base64:
        medico_nombre = datos_cita.get('medico_nombre') or 'Medico Tratante'
        firma_html = f"""
        <div style="margin-top: 40px; text-align: center;">
          <img src="{firma_base64}" alt="Firma Medico" style="max-height: 80px; max-width: 200px;" />
          <div style="border-top: 1px solid #333; width: 250px; margin: 10px auto 5px auto; padding-top: 5px;">
            <strong>{medico_nombre}</strong>
          </div>
          <div style="font-size: 12px; color: #666;">Salud Red Norte</div>
        </div>
        """

    anio_actual = datetime.datetime.now().year
    observaciones = datos_cita.get('observaciones') or 'Sin observaciones registradas.'
    
    return f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eaeaea; border-radius: 10px;">
      <div style="text-align: center; border-bottom: 2px solid #0d6efd; padding-bottom: 20px; margin-bottom: 20px;">
        <h1 style="color: #0d6efd; margin: 0;">Salud Red Norte</h1>
        <p style="color: #666; margin: 5px 0 0 0;">Resumen de Atencion Clinica</p>
      </div>

      <div style="background: #f0f7ff; padding: 15px; border-radius: 8px; margin-bottom: 25px;">
        <h3 style="margin-top: 0; color: #004085;">Datos de la Atencion</h3>
        <p style="margin: 5px 0;"><strong>Paciente:</strong> {datos_cita.get('paciente_nombre', '')}</p>
        <p style="margin: 5px 0;"><strong>RUT:</strong> {datos_cita.get('paciente_rut', '')}</p>
        <p style="margin: 5px 0;"><strong>Fecha de Atencion:</strong> {datos_cita.get('fecha', '')}</p>
        <p style="margin: 5px 0;"><strong>Especialidad:</strong> {datos_cita.get('especialidad_nombre', 'Medicina General')}</p>
        <p style="margin: 5px 0;"><strong>Procedimiento:</strong> {datos_cita.get('procedimiento_nombre', 'Consulta Medica')}</p>
      </div>

      <div>
        <h3 style="color: #333;">Observaciones / Evolucion Clinica</h3>
        <p style="white-space: pre-line; color: #444; background: #fafafa; padding: 15px; border: 1px solid #eee; border-radius: 5px;">
          {observaciones}
        </p>
      </div>

      {medicamentos_html}
      {firma_html}

      <div style="margin-top: 40px; text-align: center; font-size: 12px; color: #999; border-top: 1px solid #eee; padding-top: 20px;">
        <p>Este es un documento emitido electronicamente por Salud Red Norte.</p>
        <p>© {anio_actual} Salud Red Norte. Todos los derechos reservados.</p>
      </div>
    </div>
    """

def generar_html_confirmacion_reserva(datos):
    #retorna plantilla para confirmacion de reserva de cita
    return f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eaeaea; border-radius: 10px;">
      <h2 style="color: #0d6efd;">¡Cita Reservada con Exito!</h2>
      <p>Hola <strong>{datos.get('paciente_nombre', '')}</strong>,</p>
      <p>Tu cita en Salud Red Norte ha sido confirmada.</p>
      <div style="background: #f8f9fa; padding: 15px; border-radius: 8px; margin: 20px 0;">
        <p style="margin: 5px 0;"><strong>Fecha:</strong> {datos.get('fecha', '')}</p>
        <p style="margin: 5px 0;"><strong>Hora:</strong> {datos.get('hora', '')}</p>
        <p style="margin: 5px 0;"><strong>Sucursal:</strong> {datos.get('sucursal_nombre', '')}</p>
        <p style="margin: 5px 0;"><strong>Especialidad:</strong> {datos.get('especialidad_nombre', '')}</p>
        <p style="margin: 5px 0;"><strong>Profesional:</strong> {datos.get('medico_nombre', '')}</p>
      </div>
      <p>Por favor asiste con 15 minutos de anticipacion. Si no puedes asistir, recuerda cancelar la cita desde tu perfil.</p>
    </div>
    """

def generar_html_cancelacion_cita(datos, cancelado_por_admin=False):
    #retorna plantilla de cancelacion de cita
    mensaje = "Lamentamos informarte que tu cita ha sido cancelada por nuestro centro medico." if cancelado_por_admin else "Confirmamos que has cancelado tu cita exitosamente."
    return f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eaeaea; border-radius: 10px;">
      <h2 style="color: #dc3545;">Cita Cancelada</h2>
      <p>Hola <strong>{datos.get('paciente_nombre', '')}</strong>,</p>
      <p>{mensaje}</p>
      <div style="background: #fff3cd; border: 1px solid #ffeeba; padding: 15px; border-radius: 8px; margin: 20px 0;">
        <p style="margin: 5px 0;"><strong>Cita que fue cancelada:</strong></p>
        <p style="margin: 5px 0;">Fecha: {datos.get('fecha', '')} a las {datos.get('hora', '')}</p>
        <p style="margin: 5px 0;">Especialidad: {datos.get('especialidad_nombre', '')}</p>
      </div>
      <p>Puedes reservar una nueva cita desde nuestro portal web.</p>
    </div>
    """

def generar_html_asignacion_lista_espera(datos):
    #retorna plantilla para asignacion desde lista de espera
    return f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eaeaea; border-radius: 10px;">
      <h2 style="color: #198754;">¡Se te ha asignado una cita!</h2>
      <p>Hola <strong>{datos.get('paciente_nombre', '')}</strong>,</p>
      <p>Tenemos excelentes noticias. Se ha liberado un cupo y te hemos asignado una cita basada en tu solicitud en lista de espera.</p>
      <div style="background: #d1e7dd; border: 1px solid #badbcc; padding: 15px; border-radius: 8px; margin: 20px 0;">
        <p style="margin: 5px 0;"><strong>Fecha:</strong> {datos.get('fecha', '')}</p>
        <p style="margin: 5px 0;"><strong>Hora:</strong> {datos.get('hora', '')}</p>
        <p style="margin: 5px 0;"><strong>Sucursal:</strong> {datos.get('sucursal_nombre', '')}</p>
        <p style="margin: 5px 0;"><strong>Profesional:</strong> {datos.get('medico_nombre', '')}</p>
      </div>
      <p>Puedes confirmar tu asistencia revisando tu perfil web.</p>
    </div>
    """

def generar_html_respuesta_contacto(datos):
    #retorna plantilla para respuesta a mensajes de contacto
    return f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #eaeaea; border-radius: 10px;">
      <h2 style="color: #0d6efd;">Respuesta a tu consulta</h2>
      <p>Hola <strong>{datos.get('nombre', '')}</strong>,</p>
      <p>Hemos respondido a tu solicitud de contacto:</p>
      <div style="background: #f8f9fa; padding: 15px; border-radius: 8px; margin: 20px 0;">
        <p><em>{datos.get('respuesta', '')}</em></p>
      </div>
      <p>Saludos cordiales,<br/>Equipo de Salud Red Norte</p>
    </div>
    """
