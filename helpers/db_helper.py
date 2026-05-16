import hashlib
import json
import re
import garconnect_hlp

from bson import ObjectId
from pymongo import MongoClient
from helpers import consultaAI

def normalizar_tipo_deporte(collection):
  query = {
  "tipo_deporte": { "$exists": False },
  "tipo": {"$exists": True},
  }
  # Realiza la consulta
  results = consulta_datos(collection, query)
  # Imprime los resultados
  for result in results:
    t_deporte = str(result.get("tipo")).lower()
    if t_deporte ==  'carrera' or t_deporte == 'correr':
      t_deporte = 'run'
    collection.update_one(
      {"_id": result["_id"]},
      {
        "$set": {"tipo_deporte": t_deporte},
        "$unset": {"tipo": ""}
      })
    if result.get("hash_id", None) is None:
      result["hash_id"] = hashlib.sha256((str(result.get("id"))).encode()).hexdigest()
    print(f'Actualizado hash: {result["hash_id"]}')

def normalizar_descripcion_o_notas_del_etreno(collection):
  query = {
  "descripción": { "$exists": False },
  "descripción_o notas del etreno": { "$exists": True }
  }
  # Realiza la consulta
  results = consulta_datos(collection, query)
  # Imprime los resultados
  for result in results:
    descr = result.get("descripción_o notas del etreno")
    collection.update_one(
      {"_id": result["_id"]},
      {"$set": {"descripción": descr},
       "$unset": {"descripción_o notas del etreno": ""}})
    if result.get("hash_id", None) is None:
      result["hash_id"] = hashlib.sha256((str(result.get("id"))).encode()).hexdigest()
    print(f'Actualizado hash: {result["hash_id"]}')

def normalizar_tipo_de_entrenamiento(collection):
  query = {
  "tipo_de_entrenamiento": { "$exists": False },
  "tipo de entrenamiento": { "$exists": True }
  }
  # Realiza la consulta
  results = consulta_datos(collection, query)
  # Imprime los resultados
  for result in results:
    entreno = result.get("tipo de entrenamiento")
    collection.update_one(
      {"_id": result["_id"]},
      {"$set": {"tipo_de_entrenamiento": entreno},
       "$unset": {"tipo de entrenamiento": ""}})
    if result.get("hash_id", None) is None:
      result["hash_id"] = hashlib.sha256((str(result.get("id"))).encode()).hexdigest()
    print(f'Actualizado hash: {result["hash_id"]}')

def normalizar_nivel_de_carga(collection):
  query = {
    "$and": [
        { "nivel_de_carga": { "$ne": "bajo" } },
        {"nivel_de_carga": {"$ne": "medio/bajo"}},
        { "nivel_de_carga": { "$ne": "medio" } },
      {"nivel_de_carga": {"$ne": "medio/alto"}},
      {"nivel_de_carga": {"$ne": "alto"}},
      {"nivel_de_carga": {"$ne": "muy alto"}},
    ]
}
  # Realiza la consulta
  results = consulta_datos(collection, query)
  # Imprime los resultados
  for result in results:
    orig=result.get("nivel_de_carga")
    nuevo=normalizar_texto(result.get("nivel_de_carga"))
    collection.update_one(
      {"_id": result["_id"]},
      {"$set": {"nivel_de_carga": nuevo}})
    if result.get("hash_id",None) is None:
      result["hash_id"] = hashlib.sha256((str(result.get("id"))).encode()).hexdigest()
    print(f'Actualizado hash: {result["hash_id"]} Orig: {orig} ,Normalizado: {nuevo}')


def normalizar_texto(texto):
  """
  Normaliza el nivel de carga en un string.
  Soporta "bajo", "medio/bajo", "medio", "medio/alto" y "alto".
  """
  try:
    # Expresiones regulares para encontrar los niveles de carga
    # Normalizar frases con rango
    match = re.fullmatch(r"[123]", str(texto).strip())
    if match:
      mapa = {
        "1": "bajo",
        "2": "medio",
        "3": "alto"
      }
      return mapa[match.group()]

    match = re.search(r"\b(bajo/medio|medio/alto|muy alto|bajo|medio|alto)\b", texto, re.IGNORECASE)
    if match:
      return match.group(1).lower()

    if re.search(r"bajo\s*a\s*moderado", texto, re.IGNORECASE):
      return "medio"

    if re.search(r"bajo\s*a\s*moderado", texto, re.IGNORECASE):
      return "medio"

    if re.search(r"bajo\s*a\s*moderado|baja\s*a\s*moderada", texto, re.IGNORECASE):
      return "medio"
    if re.search(r"moderado\s*a\s*alto|moderada\s*a\s*alta|mediana\s*a\s*alta", texto, re.IGNORECASE):
      return "medio"

    if re.search(r"Moderad|Moderado\s.*|Moderada\s.*", texto, re.IGNORECASE):
      return "medio"
    if re.search(r"baja", texto, re.IGNORECASE):
      return "bajo"
    if re.search(r"alta", texto, re.IGNORECASE):
      return "alto"
    if re.search(r"media", texto, re.IGNORECASE):
      return "medio"
    return texto
  except:
    return texto

def consulta_datos(collection, query):
    # Realiza la consulta a la colección
    results = collection.find(query)
    # Convierte los resultados a una lista
    return list(results)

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
  try :
    json_mas_grande = None
    # si el texto es tiene el formato ```json {...}``` lo devuelve directamente.
    if re.search(r'```json\s*(\{.*\})\s*```', texto, re.DOTALL):
      resultado = re.search(r'```json\s*(\{.*\})\s*```', texto, re.DOTALL)
      return resultado.group(1)

    # Patrón básico para encontrar fragmentos de texto que parezcan JSON
    patrones = re.findall(r'\{.*?\}', texto, re.DOTALL)


    max_tamaño = 0

    for candidato in patrones:
      try:
        json_obj = json.loads(candidato)  # Intentar parsear el JSON
        if len(candidato) > max_tamaño:  # Comparar tamaño
          json_mas_grande = candidato
          max_tamaño = len(candidato)
      except json.JSONDecodeError:
        continue  # Ignorar si no es JSON válido
  except:
    return None
  return json_mas_grande

def choose(*values):
  for v in values:
    if v not in (None, ""):
      return v
  return None

def genera_db_json_from(origin,respuesta, template):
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

    template_data_to_insert_in_db["hash_id"] = origin['hash_id']
    template_data_to_insert_in_db["tipo_deporte"] = origin.get('tipo_deporte',template_data_to_insert_in_db.get('tipo_deporte',None))
    template_data_to_insert_in_db["zonaDominante"] = origin.get('zonaDominante',template_data_to_insert_in_db.get('zonaDominante', None))
    template_data_to_insert_in_db["titulo"] = origin.get('titulo',template_data_to_insert_in_db.get('titulo', None))
    template_data_to_insert_in_db["objetivo"] = origin.get('objetivo',template_data_to_insert_in_db.get('objetivo', None))
    template_data_to_insert_in_db["tssEstimado"] = origin.get('tssEstimado',json_extraido.get('tssEstimado', template_data_to_insert_in_db.get('tssEstimado', None)))
    template_data_to_insert_in_db["tiempoEstimado"] = origin.get('tiempoEstimado',json_extraido.get('tiempoEstimado', template_data_to_insert_in_db.get('tiempoEstimado', None)))
    template_data_to_insert_in_db["distanciaEstimada"] = origin.get('distanciaEstimada',json_extraido.get('distanciaEstimada', template_data_to_insert_in_db.get('distanciaEstimada', None)))
    template_data_to_insert_in_db["ifEstimado"] = origin.get('ifEstimado',json_extraido.get('ifEstimado', template_data_to_insert_in_db.get('ifEstimado', None)))
    template_data_to_insert_in_db["nivel_de_carga"] = json_extraido.get('nivel_de_carga',template_data_to_insert_in_db.get('nivel de carga', None))
    template_data_to_insert_in_db["tipo_de_entrenamiento"] = json_extraido.get('tipo_de_entrenamiento',template_data_to_insert_in_db.get('tipo de entrenamiento', None))
    template_data_to_insert_in_db["descripción"] = json_extraido.get('descripción', template_data_to_insert_in_db.get('descripción_o notas del etreno', None))
    template_data_to_insert_in_db["tiempoEnZonas"] = origin.get('tiempoEnZonas',template_data_to_insert_in_db.get('tiempoEnZonas', None))
    template_data_to_insert_in_db["data"] = origin.get('data', template_data_to_insert_in_db.get('data', None))
    template_data_to_insert_in_db["raw_data"] = origin.get('raw_data',json_extraido.get('raw_data',None))

  except:
    return None

  return template_data_to_insert_in_db

def enrich_raw_data(collection, query,max=5):
    # Genera un prompt para enriquecer los datos
    contador=0
    results = consulta_datos(collection, query)
    for result in results:
      data = result.get("raw_data", None)
      if data:
        if result.get('nivel_de_carga',result.get('nivel de carga',None)) is None or result.get('nivel_de_carga',result.get('nivel de carga',None)) == "":
          # print(f'data Origen= {data}')
          contador = contador+1
          print(f'{contador} de {max}')
          prompt = f"Dado esta información {data}, dame un json con la información que falta. \n" \
             f"En concreto dime: \n" \
             f"nivel_de_carga, es un valor entre bajo, medio/bajo, medio, medio/alto y alto.\n" \
             f"tipo_de_entrenamiento, puede ser carrera continua, series, farlek, cuestas, cambios de ritmo, etc.\n" \
             f"descripcion.\n"

          respuesta = consultaAI.invoke_nova_model(prompt, params={"model":{"parameters":{"max_tokens": 1024,"temperature": 0.1}}},model_id="amazon.nova-lite-v1:0")
          # print(f'Respuesta= {respuesta}')
          json = genera_db_json_from(result, respuesta, "template_planed_wokout_run")
          json['model_id'] = query.get('model_id',None)
          json['hash_id'] = result["hash_id"]
          # print(f'json= {json}')
          # Actualiza el documento en la colección
          collection.update_one({"_id": result["_id"]}, {"$set": json})
          collection.update_one({"_id": result["_id"]}, {"$unset": {"nivel de carga":"","tipo de entrenamiento":"", "descripción_o notas del etreno":""}})
          if contador >= max:
            return True
        if result.get("nivel de carga",None) != None:
          # Normaliza el nivel de carga
          nuevo = normalizar_texto(result.get("nivel de carga"))
          print(f'Actualizado hash: {result["hash_id"]} Orig: {result.get("nivel de carga")} ,Normalizado: {nuevo}')
          collection.update_one(
            {"_id": result["_id"]},
            {"$set": {"nivel_de_carga": nuevo},
             # "$set": {"tipo_de_entrenamiento": result["tipo de entrenamiento"]},
             # "$set": {"descripción": result["descripción_o notas del etreno"]},
             "$unset": {"nivel de carga": ""},
             # "$unset": {"tipo de entrenamiento": ""},
             # "$unset": {"descripción_o notas del etreno": ""}
             })

    return True

def crear_sesion_entreno(collection, prompt, model_id):
    hash_id = hashlib.sha256((str(prompt+model_id)).encode()).hexdigest()
    # inserta el documento en la colección si no existe previamente el hash_id
    if collection.find_one({"hash_id": hash_id}):
      print(f'Ya existe el hash_id: {hash_id}')
      return False

    # respuesta = consultaAI.invoke_nova_model(prompt, params={"model": {"parameters": {"max_tokens": 1024, "temperature": 0.1}}}, model_id=model_id)
    if model_id.startswith('amazon.titan'):
      respuesta = consultaAI.invoke_titan_model(prompt,params={"model": {"parameters": {"max_tokens": 2048,"temperature": 0.1,"top_p": 0.9}}},model_id=model_id)
    if model_id.startswith('us.anthropic'):
      respuesta = consultaAI.invoke_anthropic_model(prompt, params={"maxTokenCount": 2048,"temperature": 0.1,}, model_id=model_id)

    print(f'Respuesta= {respuesta}')
    r_json = {}
    try:
      r_json = json.loads(extraer_json_mas_grande(respuesta))
    except:
      pass
    r_json['model_id'] = model_id
    r_json['hash_id'] = hash_id
    r_json['raw_data'] = respuesta
    r_json['query'] = prompt
    # print(f'json= {r_json}')



    collection.insert_one(r_json)
    return True


def generate_prompt(disciplina, carga, tipo, comentario,t_min=45,t_max=60, tss_min=45, tss_max=150, t_cal_min=10,t_cal_max=20):
  with open(f'../templates/template_planed_wokout_{disciplina}.json', 'r') as file:
    template = json.load(file)

  prompt = f"Genera una JSON con un entreno que cumpla las siguientes características: \n" \
           f"Tipo_de_entreno: {disciplina}\n" \
           f"nivel_de_carga: {carga} \n" \
           f"tipo_de_entrenamiento: {tipo} \n " \
           f"El tiempo total del entreno puede variar entre {t_min} y {t_max} min (dependiendo de la carga, a mas carga mas tiempo), pero debes definirlo tu. \n" \
           f"tssEstimado:  puede variar entre {tss_min} y {tss_max} (dependiendo de la carga, a mas carga mas TSS), pero debes definirlo tu. \n" \
           f"El calentamiento: por lo general entre {t_cal_min} y {t_cal_max} min \n" \
           f"El enfriamiento: por lo general entre 5 y 10 min \n" \
           f"El json de salida debe ajustarse al template: {template}." \
           f"No hagas código python, solo debes responder con un JSON, y detallando lo maximo la fase del segmento principal." \
           f"El detalle del segmento principal es tu principal objetivo, debes ser muy claro en el número de series, tiempos, bloques y distancias. \n" \
           f"Siempre que puedas, debes responder en español.\n " \
           f"Ten en cuenta además: {comentario} \n"
  return prompt


def is_exist_garmin_workout(param,collection):
  query = {
    "_id": param.get('_id')
  }
  results = collection.find_one(query)
  if results:
    if results.get('garmin_workout',None) is not None:
      return True
  return False


def update_garmin_workout(id, garmin_workout_data,collection):
  updated = collection.update_one(
    {"_id": id},
    {"$set": {"garmin_workout": garmin_workout_data}})
  return updated


def obtener_entrenos_por_disciplina():
  # Busca todos los valores posibles de nivel de tipo_entreno y muestra la cantidad de entrenos de c/u
  resultado = collection.aggregate([
      {"$group": {
          "_id": "$tipo_deporte",  # campo por el que agrupar
          "conteo": {"$sum": 1}
      }}
  ])
  return resultado

if __name__ == '__main__':
  client = MongoClient('mongodb://root:example@localhost', 27017)
  db = client['workouts']
  collection = db['plans']

  # # Mueve los documentos de prubas a plans
  # documentos = list(db['pruebas'].find({}))
  # if documentos:
  #   collection.insert_many(documentos)  # Copiar
  #   db['pruebas'].delete_many({})  # Borrar después de copiar
  #   print(f"Movidos {len(documentos)} documentos de 'pruebas' a 'plans'.")
  # else:
  #   print("No hay documentos en 'pruebas'.")

  # normalizar_descripcion_o_notas_del_etreno(collection)
  # normalizar_tipo_deporte(collection)

  # # Busca todos los valores posibles de tipo de deporte y normalizalos en DB
  # resultado = list(collection.aggregate([
  #     {"$group": {
  #         "_id": "$tipo_deporte",  # campo por el que agrupar
  #         "conteo": {"$sum": 1}
  #     }},
  #     {"$sort": {"count": -1}}
  # ]))
  # for doc in resultado:
  #   print(f"Valor: {doc['_id']} - Cantidad: {doc['conteo']}")

  resultado = obtener_entrenos_por_disciplina()
  for doc in resultado:
    print(f"Valor: {doc['_id']} - Cantidad: {doc['conteo']}")


  #consulta los documentos que la key "tipo de entrenamiento" contenga "series" y que el "nivel de carga" sea "alta"
  query = {
    "_id": ObjectId("680121f89ea35ecf33da2107"),
    "tipo_deporte":{"$regex": "bike"},
    "tipo_de_entrenamiento": {"$regex": ".*rod.*"},
    # "model_id": {"$regex": ".*cla.*"},
    "nivel_de_carga": {"$regex": ".*med.*"},
  }
  # Realiza la consulta
  results = consulta_datos(collection, query)
  # Imprime los resultados

  # # Obtener un documento aleatorio
  # results = list(collection.aggregate([
  #   {"$sample": {"size": 10}}
  # ]))


  cont=0
  for result in results:
    cont = cont+1
  ## Genera el workout en formato workout de garmin connect
    if not is_exist_garmin_workout(result,collection):
      with open(f'../templates/template-workout-{result["tipo_deporte"].lower()}.json', 'r') as file:
        template_import = json.load(file)
      prompt = f"Dado esta información {result}, genera un workout en formato json y que pueda importar en garmin-connect. \n " \
               f"Asegúrate de que el formato sea correcto y que incluya todos los campos necesarios. \n" \
               f"Puedes utilizar este template como formato de ejemplo: {template_import}." \
               f"Asegúrate de que el workoutName sea el mismo que el del entreno. \n" \
               f"El resultado debe ser pura y explusivamente un JSON." \
               f"Debes tener en cuenta que los segmentos en la entrada son los workoutSteps del json generado." \

      ## Llama al modelo para generar al workout en formato garmin
      # garmin_workout_data = consultaAI.invoke_titan_model(prompt,params={"model": {"parameters": {"max_tokens": 3000,"temperature": 0.1,"top_p": 0.9}}},model_id="amazon.titan-text-premier-v1:0")
      garmin_workout_data = consultaAI.invoke_nova_model(prompt, params={"model":{"parameters":{"max_tokens": 3000,"temperature": 0.1}}},model_id="us.amazon.nova-premier-v1:0")
      # garmin_workout_data = consultaAI.invoke_anthropic_model(prompt, params= {"maxTokenCount": 10000,"temperature": 0.1,}, model_id="us.anthropic.claude-3-7-sonnet-20250219-v1:0")
      update_garmin_workout(result.get('_id'), garmin_workout_data,collection)
    else:
      # si el workout existe pero no se ha aceptado, lo vuelve a generar
      if not result.get('garmin_workout_accepted',None):
        with open(f'../templates/template-workout-{result["tipo_deporte"].lower()}.json', 'r') as file:
          template_import = json.load(file)
        prompt = f"Dado esta informaciónde base: {result['raw_data']}, y este workout de garmin generado a partir de la info: {result['garmin_workout']}, " \
                 f"que no es correcto, vuele a generar un workout en formato json y que pueda importar en garmin-connect, y que éste si lo acepte. \n " \
                 f"Utiliza este template como formato de ejemplo: {template_import}." \
                 f"Asegúrate de que el formato sea correcto y que incluya todos los campos necesarios. \n" \
                 f"Debes tener en cuenta que los segmentos en la entrada son los workoutSteps del json generado." \
                 f"El resultado debe ser pura y explusivamente un JSON."
          ## Llama al modelo para generar al workout en formato garmin
        # garmin_workout_data = consultaAI.invoke_titan_model(prompt,params={"model": {"parameters": {"max_tokens": 3000,"temperature": 0.1,"top_p": 0.9}}},model_id="amazon.titan-text-premier-v1:0")
        garmin_workout_data = consultaAI.invoke_nova_model(prompt, params={"model":{"parameters":{"max_tokens": 3000,"temperature": 0.1}}},model_id="us.amazon.nova-premier-v1:0")
        # garmin_workout_data = consultaAI.invoke_anthropic_model(prompt, params= {"maxTokenCount": 10000,"temperature": 0.1,}, model_id="us.anthropic.claude-3-7-sonnet-20250219-v1:0")
        update_garmin_workout(result.get('_id'), garmin_workout_data,collection)


    ## crear archivo JSON
    with open(f'../workouts/{result["tipo_deporte"].lower()}/{result.get("_id")}.json', 'w') as file:
      file.write(garmin_workout_data)
    print(f'Entreno {cont} de {len(results)} generado.')




  # # mira en raw_data y obtiene en nivel de carga del entreno y lo actualiza en el propio documento de la DB
  # query = {"model_id": "amazon.nova-lite-v1:0"}
  # results = enrich_raw_data(collection, query)

  # normalizar_nivel_de_carga(collection)

  # # Busca todos los valores posibles de nivel de carga y normalizalos en DB
  # resultado = collection.aggregate([
  #     {"$group": {
  #         "_id": "$nivel_de_carga",  # campo por el que agrupar
  #         "conteo": {"$sum": 1}
  #     }}
  # ])
  # for doc in resultado:
  #   print(f"Valor: {doc['_id']} - Cantidad: {doc['conteo']}")

  # normalizar_tipo_de_entrenamiento(collection)
  # # Busca todos los valores posibles de nivel_de_carga y normalizalos en DB


 ### PLAN DE RUN
  # with open(f'../templates/template_planed_wokout_run.json', 'r') as file:
  #   template = json.load(file)
  #
  # collection = db['pruebas']
  # zonas = ["recuperación", "aeróbica", "umbral", "anaeróbica", "VO2 max", "velocidad máxima"]
  #
  # for tipo in  ("series cortas","series largas", "cuestas", "cambios de ritmo", "pirámide"):
  #   for nro, carga in enumerate(["bajo", "bajo/medio", "medio", "medio/alto", "alto", "muy alto"]):
  #       comentario = ["Se bien detallado en el entreno que planifiques."]
  #       if tipo == "cuestas":
  #         comentario.append("Recuerda que el entreno es en cuestas, no en llano, por lo que lo debes tratar como series muy cortas de no mas de 200 mts. \n")
  #       if tipo == "pirámide":
  #         comentario.append(
  #           "Recuerda que el entreno es en pirámide. Debes ser detallado en la distancia de cada bloque y los tiempos de descanso entre estos. \n")
  #      # comentario.append(f"Ten en cuenta que la zona dominante debería ser: {zonas[nro]}.\n")
  #       prompt = generate_prompt("run",carga, tipo, comentario)
  #       print(f'Pregunta: {"run",carga, tipo, comentario}')
  #       # crear_sesion_entreno(collection,prompt, "amazon.titan-text-premier-v1:0")
  #       crear_sesion_entreno(collection, prompt, "us.anthropic.claude-3-7-sonnet-20250219-v1:0")

  # # PLAN DE SWIM
  # with open(f'../templates/template_planed_wokout_swim.json', 'r') as file:
  #   template = json.load(file)
  #
  # zonas = ["recuperación", "aeróbica", "umbral", "anaeróbica", "velocidad máxima"]
  #
  # for tipo in  ("series cortas","series largas", "pirámide", "técnica"):
  #   for nro, carga in enumerate(["bajo", "bajo/medio", "medio", "medio/alto", "alto"]):
  #       comentario = ["Se bien detallado en el entreno que planifiques."]
  #       if tipo == "técnica":
  #         comentario.append("Recuerda que el entreno es de técnica, Tienes que utilizar pul-buoy, palas y/o tabla. \n")
  #         if carga == "medio" or carga == "medio/alto" or carga == "alto":
  #           continue
  #       if tipo == "pirámide":
  #         comentario.append(
  #           "Recuerda que el entreno es en pirámide. Debes ser detallado en la distancia de cada bloque y los tiempos de descanso entre estos. \n")
  #       # comentario.append(f"Ten en cuenta que la zona dominante debería ser: {zonas[nro]}.\n")
  #       comentario.append(f"Ten en cuenta que el largo de la piscina es de 25 metros, por lo que las distancias deben estar alineadas a esto. \n")
  #       prompt = generate_prompt("swim",carga, tipo, comentario)
  #       print(f'Pregunta: {"swim",carga, tipo, comentario}')
  #       # crear_sesion_entreno(collection,prompt, "amazon.titan-text-premier-v1:0")
  #       crear_sesion_entreno(collection, prompt, "us.anthropic.claude-3-7-sonnet-20250219-v1:0")

  # ## PLAN DE BIKE
  # with open(f'../templates/template_planed_wokout_bike.json', 'r') as file:
  #   template = json.load(file)
  #
  # collection = db['plans']
  # zonas = ["recuperación", "aeróbica", "umbral", "anaeróbica", "VO2 max", "velocidad máxima"]
  #
  #
  # for tipo in  ("series cortas","series largas", "cuestas", "intervalos", "rodaje contínuo", "pirámide", "rodillo"):
  #   for nro, carga in enumerate(["bajo", "bajo/medio", "medio", "medio/alto", "alto", "muy alto"]):
  #       comentario = ["Se bien detallado en el entreno que planifiques."]
  #       if tipo == "cuestas":
  #         comentario.append("Recuerda que el entreno es de bici en cuestas. Por lo que una o varias subidas a puertos es factible.\n")
  #       if tipo == "pirámide":
  #         comentario.append(
  #           "Recuerda que el entreno es en pirámide. Debes ser detallado en la distancia de cada bloque y los tiempos de descanso entre estos.\n")
  #       if tipo == "rodillo":
  #         comentario.append("Ten en cuenta que el entreno es en rodillo, por lo que el tiempo total del entreno no debe durar mas de 1:30 hs.\n")
  #       #comentario.append(f"Ten en cuenta que la zona dominante debería ser: {zonas[nro]}.\n")
  #
  #       if tipo == "rodillo":
  #         prompt = generate_prompt("bike",carga, tipo, comentario,t_min=45, t_max=70)
  #       else:
  #         prompt = generate_prompt("bike", carga, tipo, comentario,t_min=75, t_max=180, tss_max=200,t_cal_max=45)
  #
  #       print(f'Pregunta: {"bike",carga, tipo, comentario}')
  #       crear_sesion_entreno(collection, prompt, "us.anthropic.claude-3-7-sonnet-20250219-v1:0")
  #

  # ## PLAN DE PESAS
  # with open(f'../templates/template_planed_wokout_bike.json', 'r') as file:
  #   template = json.load(file)
  #
  # collection = db['plans']
  # zonas = ["recuperación", "aeróbica", "umbral", "anaeróbica", "VO2 max", "velocidad máxima"]
  #
  #
  # for tipo in  ("series cortas","series largas", "cuestas", "intervalos", "rodaje contínuo", "pirámide", "rodillo"):
  #   for nro, carga in enumerate(["bajo", "bajo/medio", "medio", "medio/alto", "alto", "muy alto"]):
  #       comentario = ["Se bien detallado en el entreno que planifiques."]
  #       if tipo == "cuestas":
  #         comentario.append("Recuerda que el entreno es de bici en cuestas. Por lo que una o varias subidas a puertos es factible.\n")
  #       if tipo == "pirámide":
  #         comentario.append(
  #           "Recuerda que el entreno es en pirámide. Debes ser detallado en la distancia de cada bloque y los tiempos de descanso entre estos.\n")
  #       if tipo == "rodillo":
  #         comentario.append("Ten en cuenta que el entreno es en rodillo, por lo que el tiempo total del entreno no debe durar mas de 1:30 hs.\n")
  #       #comentario.append(f"Ten en cuenta que la zona dominante debería ser: {zonas[nro]}.\n")
  #
  #       if tipo == "rodillo":
  #         prompt = generate_prompt("bike",carga, tipo, comentario,t_min=45, t_max=70)
  #       else:
  #         prompt = generate_prompt("bike", carga, tipo, comentario,t_min=75, t_max=180, tss_max=200,t_cal_max=45)
  #
  #       print(f'Pregunta: {"bike",carga, tipo, comentario}')
  #       crear_sesion_entreno(collection, prompt, "us.anthropic.claude-3-7-sonnet-20250219-v1:0")
  #