import hashlib
import json
import re

from opendata import OpenData
from pymongo import MongoClient

from helpers import consultaAI

od = OpenData()

estructura_json = {"tipo_deporte": "Run",
                   "zonaDominante": "...",
                   "titulo": "...",
                   "objetivo": "...",
                   "tssEstimado": "...",
                   "tiempoEstimado": "...",
                   "distanciaEstimada": "...",
                   "ifEstimado": "... - basado en GOVSS, Puntos Daniels, TRIMP o cualquier otro método de estimación de intensidad de entrenamiento que encuentres.",
                   "nivel de carga": "... - según tu interpretación de Análisis de Intensidad detectado",
                   "tipo de entrenamiento": "...- según si has detectado un entrenamiento de resistencia, velocidad, fuerza, cambios de ritmos, series, carreca continua, etc.",
                   "descripción_o notas del etreno": "...- la descripción del entrenamiento que has podido inferir...",
                   "tiempoEnZonas": {
                     "z1": 0,
                     "z2": 0,
                     "z3": 0,
                     "z4": 0,
                     "z5": 0,
                     "z6": 0
                   },
                   "data": {
                     "segments": [{"phase": "Calentamiento", "etc": "..."},
                                  {"phase": "Parte Principal", "etc": "..."},
                                  {"phase": "Enfriamiento", "etc": "..."}],

                   },
                   }


def aws_model(model, user_query):

  if model.startswith('us.anthropic'):
    params = {
      "maxTokenCount": 2048,
      "temperature": 0.1,
    }
    result = consultaAI.invoke_anthropic_model(user_query, params, model)
  elif model.startswith('amazon.titan'):
    params = {
      "model": {
        "parameters": {
          "max_tokens": 2048,
          "temperature": 0.1,
          "top_p": 0.9
        }
      }
    }

    result = consultaAI.invoke_titan_model(user_query, params, model)
  elif model.startswith('amazon.nova'):
    params = {
      "model": {
        "parameters": {
          "max_tokens": 2048,
          "temperature": 0.1,
          "top_p": 0.9
        }
      }
    }
    result = consultaAI.invoke_nova_model(user_query, params, model)

  return result


import re


def extraer_tiempo(texto):
  """
  Extrae un tiempo de un string y lo normaliza en minutos (min).
  Redondea a enteros o a 0.5 min.
  Muestra decimales solo si son .5.
  Soporta horas (h), minutos (min) y segundos (s).
  """
  try:
    # Revisar si el formato es HH:MM:SS
    match = re.match(r"(\d+):(\d{2}):(\d{2})", texto)
    if match:
      horas = int(match.group(1))
      minutos = int(match.group(2))
      segundos = int(match.group(3))

      # Convertir todo a minutos
      total_minutos = horas * 60 + minutos + segundos / 60

      # Redondear siempre a enteros o 0.5 min
      total_minutos = round(total_minutos * 2) / 2

      # Formatear la salida
      return f"{int(total_minutos)} min" if total_minutos.is_integer() else f"{total_minutos:.1f} min"

    # El código original para manejar "h", "min", "s"
    match = re.search(r"(\d+\.?\d*)\s*(h|min|s|hora|minutos)", texto, re.IGNORECASE)
    if match:
      valor, unidad = float(match.group(1)), match.group(2).lower()

      # Convertir a minutos
      if unidad == "h":
        valor *= 60  # Convertir horas a minutos
      elif unidad == "s":
        valor /= 60  # Convertir segundos a minutos

      # Redondear siempre a enteros o 0.5 min
      valor = round(valor * 2) / 2

      # Formatear la salida
      return f"{int(valor)} min" if valor.is_integer() else f"{valor:.1f} min"

    return texto
  except:
    return texto


def extraer_distancia(texto):
  """
  Extrae una distancia de un string y la normaliza en kilómetros (km).
  Soporta metros (m), kilómetros (km) y millas (mi).
  """
  try:
    # Expresión regular para encontrar números seguidos de una unidad (m, km, mi)
    match = re.search(r"(\d+\.?\d*)\s*(km|m|mi|metros|kilometros)", texto, re.IGNORECASE)

    if not match:
      return texto

    valor, unidad = float(match.group(1)), match.group(2).lower()

    # Convertir a kilómetros
    if unidad == "m":
      valor /= 1000  # Convertir metros a km
    elif unidad == "mi":
      valor *= 1.60934  # Convertir millas a km
    # Redondear siempre a enteros o 0.5 km
    valor = round(valor * 2) / 2

    # Formatear la salida (sin decimales si es entero, con .5 si aplica)
    resultado = f"{int(valor)} km" if valor.is_integer() else f"{valor:.1f} km"
    return resultado
  except:
    return texto

def extraer_numero(texto):
  try:
    numeros = re.findall(r"\d+\.\d+", texto)
    if numeros:
      return float(numeros[0])
    else:
      return texto
  except:
    return texto

def extraer_json_mas_grande(texto):
  # Patrón básico para encontrar fragmentos de texto que parezcan JSON
  patrones = re.findall(r'\{.*?\}', texto, re.DOTALL)

  json_mas_grande = None
  max_tamaño = 0

  for candidato in patrones:
    try:
      json_obj = json.loads(candidato)  # Intentar parsear el JSON
      if len(candidato) > max_tamaño:  # Comparar tamaño
        json_mas_grande = candidato
        max_tamaño = len(candidato)
    except json.JSONDecodeError:
      continue  # Ignorar si no es JSON válido

  return json_mas_grande

def genera_db_json_from(respuesta, hash_id, template):
  patron = r'```json\s*(\{.*\})\s*```'
  try:
    resultado = re.search(patron, respuesta, re.DOTALL)
    if resultado:
      json_extraido = resultado.group(1)
      json_extraido = json.loads(json_extraido)
    else:
      json_extraido = extraer_json_mas_grande(respuesta)

    # Genera el json que se insertará en la base de datos en base al template template_planed_wokout
    with open(f'../templates/{template}.json', 'r') as file:
      template_data_to_insert_in_db = json.load(file)

    template_data_to_insert_in_db["hash_id"] = hash_id
    template_data_to_insert_in_db["tipo_deporte"] = json_extraido.get('tipo_deporte', template_data_to_insert_in_db.get('tipo_deporte', None))
    template_data_to_insert_in_db["zonaDominante"] = json_extraido.get('zonaDominante', template_data_to_insert_in_db.get('zonaDominante', None))
    template_data_to_insert_in_db["titulo"] = json_extraido.get('titulo', template_data_to_insert_in_db.get('titulo', None))
    template_data_to_insert_in_db["objetivo"] = json_extraido.get('objetivo', template_data_to_insert_in_db.get('objetivo', None))
    template_data_to_insert_in_db["tssEstimado"] = extraer_numero(json_extraido.get('tssEstimado', template_data_to_insert_in_db.get('tssEstimado', None)))
    template_data_to_insert_in_db["tiempoEstimado"] = extraer_tiempo(json_extraido.get('tiempoEstimado', template_data_to_insert_in_db.get('tiempoEstimado', None)))
    template_data_to_insert_in_db["distanciaEstimada"] = extraer_distancia(json_extraido.get('distanciaEstimada', template_data_to_insert_in_db.get('distanciaEstimada', None)))
    template_data_to_insert_in_db["ifEstimado"] = extraer_numero(json_extraido.get('ifEstimado', template_data_to_insert_in_db.get('ifEstimado', None)))
    template_data_to_insert_in_db["nivel_de_carga"] = json_extraido.get('nivel_de_carga', template_data_to_insert_in_db.get('nivel de carga', None))
    template_data_to_insert_in_db["tipo_de_entrenamiento"] = json_extraido.get('tipo_de_entrenamiento', template_data_to_insert_in_db.get('tipo de entrenamiento', None))
    template_data_to_insert_in_db["descripción"] = json_extraido.get('descripción', template_data_to_insert_in_db.get('descripción_o notas del etreno', None))
    template_data_to_insert_in_db["tiempoEnZonas"] = json_extraido.get('tiempoEnZonas', template_data_to_insert_in_db.get('tiempoEnZonas', None))
    template_data_to_insert_in_db["data"] = json_extraido.get('data', template_data_to_insert_in_db.get('data', None))
    template_data_to_insert_in_db["raw_data"] = respuesta
  except:
    return None

  return template_data_to_insert_in_db


def export_collection(collection, filename):
  # for every document in the collection put it in a list and finally write a json file
  data = []
  for document in collection.find():
    # remove the _id field from the document
    document.pop('_id', None)
    data.append(document)
  # write the data to a json file
  with open(filename, 'w') as file:
    json.dump(data, file, indent=4)
  return True

if __name__ == '__main__':
  finish = False
  inserciones = 10
  # Connect to MongoDB
  client = MongoClient('mongodb://root:example@172.19.0.3', 27017)
  db = client['workouts']
  collection = db['plans']

  # #Crea Backup de la colección
  # export_collection(collection, 'export_plans.json')
  # exit (0)

  # model = 'amazon.titan-text-premier-v1:0'
  model = 'amazon.nova-micro-v1:0'
  model = 'amazon.nova-lite-v1:0'
  model = 'us.anthropic.claude-3-7-sonnet-20250219-v1:0'
  # model = 'amazon.titan-text-premier-v1:0' (este no le da formato json)
  # model = 'amazon.titan-text-express-v1' (este no le da formato json)
  contador_sesiones = 0
  lista_local = od.local_athletes()
  lista_ids_local =[]
  for loc_ath in lista_local:
    lista_ids_local.append(loc_ath.id)

  for athlete in od.remote_athletes():
    if athlete.id in lista_ids_local:
      continue
    try:
      activities = athlete.activities()
      for activity in activities:
        if activity.metadata['sport'] == 'Run':
          hash_id = hashlib.sha256((athlete.id + activity.metadata['date']).encode()).hexdigest()

          # Verificar si el hash ya existe en la colección
          existing_doc = collection.find_one({"hash_id": hash_id})
          if existing_doc:
            print(f"El plan {hash_id} ya existe en la colección.")
          else:
            print(f'Generando plan a partir de un entreno dado el día {activity.metadata["date"]}...')
            user_query = f"Dado esta metadata: {activity.metadata} y el archivo adjuto, analiza e interpreta el entreno en cuestión y luego infiere la planificación/sesión de entrenamiento correspondiente que peuda encajar con estos datos. \n" \
                                 f"Siempre que puedas calcula el TSS (TRIMP) y selecciona éste para un json que generarás luego. " \
                                 f"El nivel_de_carga intenta definirlo entre 6 valores, bajo, bajo/medio, medio, medio/alto, alyo y muy alto. " \
                                 f"El tipo de entrenamiento puede ser: carrera continua, cuestas (lo puedes detectar si hay desnivel repetitivo), series (lo detectas si hay segmentos de intensidad con momentos de descanso entre 60seg y 120seg), " \
                                 f"cambios de ritmos, pirámide, etc. " \
                                 f"Finalmente genera un json con la siguiente estructura: {estructura_json}"
            respuesta = aws_model(model,user_query)
            # print(respuesta)

            json_to_insert = genera_db_json_from(respuesta, hash_id,'template_planed_wokout_run')
            if json_to_insert:
              json_to_insert['model_id'] = model
              collection.insert_one(json_to_insert)
              print(f"Plan insertado correctamente. ({contador_sesiones + 1}/{inserciones})")
              contador_sesiones =contador_sesiones + 1
            else:
              json_to_insert = {}
              json_to_insert['model_id'] = model
              json_to_insert['raw_data'] = respuesta
              json_to_insert['hash_id'] = hash_id
              json_to_insert['prompt'] = user_query
              collection.insert_one(json_to_insert)
              print(f"Plan insertado sin formato.  ({contador_sesiones + 1}/{inserciones})")
              contador_sesiones = contador_sesiones+ 1
            if contador_sesiones >= inserciones:
              finish = True
              exit(0)
      athlete.store_locally(data=False)
    except:
      if finish:
        exit (0)
      continue
    pass

  # athlete = od.get_remote_athlete('000c6417-e1e4-497e-89e6-bb21e17ec355')
  # athlete.store_locally(data=False)
  # activities = athlete.activities()
  # for _,activity in enumerate(activities):
  #     if activity.metadata['sport'] == 'Run':
  #         athlete.metadata['ATHLETE']
  #         print(activity.metadata)
  #
  #     pass
