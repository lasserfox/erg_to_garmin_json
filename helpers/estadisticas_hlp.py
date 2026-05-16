import fitparse
from datetime import datetime, timedelta

def analizar_entrenamiento_equilibrado_run(fit_file_path, drop_start=10, drop_end=5):
  try:
    fit_file = fitparse.FitFile(fit_file_path)

    # Extraer los mensajes de registro (records)
    records = fit_file.get_messages("record")

    # Recopilar todos los registros con sus timestamps y datos relevantes
    all_records = []
    for record in records:
      timestamp = None
      heart_rate = None
      power = None

      for data in record:
        if data.name == 'timestamp':
          timestamp = data.value
        elif data.name == 'heart_rate':
          heart_rate = data.value
        elif data.name == 'power':
          power = data.value
        elif data.name == 'speed':
          ritmo = data.value

      if timestamp:
        all_records.append({
          'timestamp': timestamp,
          'heart_rate': heart_rate,
          'power': power,
          'ritmo': ritmo
        })

    # Ordenar registros por timestamp
    all_records.sort(key=lambda x: x['timestamp'])

    if all_records:
      # Definir tiempos de recorte usando los parámetros
      tiempo_recorte_inicio = timedelta(minutes=drop_start)
      tiempo_recorte_fin = timedelta(minutes=drop_end)

      # Calcular tiempo de inicio y fin originales
      tiempo_inicio_original = all_records[0]['timestamp']
      tiempo_fin_original = all_records[-1]['timestamp']

      # Mostrar el inicio de la sesión
      print(f"Inicio de la sesión: {tiempo_inicio_original}")

      # Mostrar el tiempo total de la sesión
      print(f"Tiempo total de la sesión: {tiempo_fin_original - tiempo_inicio_original}")

      # mostrar el tiempo que se descartará al inicio y al final de la sesión
      print(f"Tiempo descartado al inicio de la sesión: {tiempo_recorte_inicio} (warm-up)")
      print(f"Tiempo descartado al final de la sesión: {tiempo_recorte_fin} (cool-down)")

      # Calcular tiempo ajustado
      tiempo_inicio_ajustado = tiempo_inicio_original + tiempo_recorte_inicio
      tiempo_fin_ajustado = tiempo_fin_original - tiempo_recorte_fin

      # Filtrar registros dentro del rango deseado
      registros_filtrados = [record for record in all_records
                             if tiempo_inicio_ajustado <= record['timestamp'] <= tiempo_fin_ajustado]

      # Calcular la duración del entrenamiento efectivo
      if registros_filtrados:
        inicio = registros_filtrados[0]['timestamp']
        fin = registros_filtrados[-1]['timestamp']
        tiempo_total = fin - inicio

        # Calcular el punto medio del tiempo efectivo
        punto_medio = inicio + tiempo_total / 2

        # Dividir registros en primera y segunda mitad
        primera_mitad = [record for record in registros_filtrados
                         if record['timestamp'] <= punto_medio]
        segunda_mitad = [record for record in registros_filtrados
                         if record['timestamp'] > punto_medio]

        # Calcular medias de la primera mitad
        heart_rates_primera = [r['heart_rate'] for r in primera_mitad if r['heart_rate'] is not None]
        power_primera = [r['power'] for r in primera_mitad if r['power'] is not None]
        ritmo_primera = [r['ritmo'] for r in primera_mitad if r['ritmo'] is not None]

        media_hr_primera = sum(heart_rates_primera) / len(heart_rates_primera) if heart_rates_primera else 0
        media_power_primera = sum(power_primera) / len(power_primera) if power_primera else 0
        media_ritmo_primera = sum(ritmo_primera) / len(ritmo_primera) if ritmo_primera else 0

        # Calcular medias de la segunda mitad
        heart_rates_segunda = [r['heart_rate'] for r in segunda_mitad if r['heart_rate'] is not None]
        power_segunda = [r['power'] for r in segunda_mitad if r['power'] is not None]
        ritmo_segunda = [r['ritmo'] for r in segunda_mitad if r['ritmo'] is not None]

        media_hr_segunda = sum(heart_rates_segunda) / len(heart_rates_segunda) if heart_rates_segunda else 0
        media_power_segunda = sum(power_segunda) / len(power_segunda) if power_segunda else 0
        media_ritmo_segunda = sum(ritmo_segunda) / len(ritmo_segunda) if ritmo_segunda else 0

        return {
          "archivo": fit_file_path,
          "tiempo_total": tiempo_fin_original- tiempo_inicio_original,
          "tiempo_punto_medio": punto_medio,
          "primera_mitad": {
            "registros": len(primera_mitad),
            "media_pulsaciones": round(media_hr_primera, 1),
            "media_potencia": round(media_power_primera, 1),
            "media_ritmo": round(media_ritmo_primera, 1),
          },
          "segunda_mitad": {
            "registros": len(segunda_mitad),
            "media_pulsaciones": round(media_hr_segunda, 1),
            "media_potencia": round(media_power_segunda, 1),
            "media_ritmo": round(media_ritmo_segunda, 1)
          }
        }
      else:
        return {"error": "No quedan registros después de recortar"}
    else:
      return {"error": "No se encontraron registros de tiempo en el archivo"}

  except FileNotFoundError:
    return {"error": f"No se pudo encontrar el archivo en {fit_file_path}"}
  except Exception as e:
    return {"error": f"Error al procesar el archivo: {str(e)}"}

