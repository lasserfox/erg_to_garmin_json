import re
import os
import json
from datetime import datetime

import requests
from random import random
from json_extractor import JsonExtractor

from pymongo import MongoClient

json_ejemplo = {  "tipo": "bike",
                  "zonaDominante": "anaerobic",
                  "titulo": "AC-W3",
                  "slug": [
                    "ac-w3-3"
                  ],
                  "tssEstimado": "133",
                  "tiempoEstimado": 4440,
                  "distanciaEstimada": "1000 mts",
                  "ifEstimado": "1.04",
                  "data": {
                    "segments": [],
                  },
                  "nivel de carga": 3,
                  "tipo de entrenamiento": "intervalos",
                  "descripción_etreno": "<resumen detallado>",
                  }


def get_max_id(collection):
  # Find the document with the highest id
  highest_id_document = collection.find_one(sort=[("id", -1)])

  # If the collection is not empty, return the highest id
  if highest_id_document is not None:
    return highest_id_document['id']

  # If the collection is empty, return 0
  return 0


def enrich_data_local(model, data):
  prompt = f'You are an expert in creating jsons, and you know about training plans. Given the following json that represents a training session, you must analyze it and interpret it.  \n' \
           f'The json is the following: "{data}". \n' \
           f'The part of the segments is in ERG format. ' \
           f'Your response must also be a JSON in which you must add an element called "load level" that can have three values, where 1 is the lightest, 2 is medium load, and 3 is highest intensity.' \
           f'In addition, you must also add an element called "training type" that can be "strength","endurance","speed","power","threshold","intervals","recovery","warm-up","cool-down","technique","mixed","other". \n' \
           f'In addition, you must also add an summary in Spanish, no more than 3 lines, and stored in a field "description_etreno". \n' \
           f'I repeat, your answer must be purely and exclusively in JSON format. \n' \
           f'You must also calculate the estimated distance of the training and store it in the element "distanceEstimated" in text format. \n' \
           f'An example of the output that you should give would be something like this: "{json_ejemplo}".' \
           f'The answer must be a JSON text, not Python, not description, not another thing, only JSON is alowed as response.'

  print(f'Pregunta: {prompt}')

  url = "http://localhost:11434/api/generate"
  headers = {
    "Content-Type": "application/json"
  }
  payload = {
    "model": model,
    "prompt": prompt,
    "stream": False
  }

  try:
    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    enriched_data = response.json()
    return enriched_data['response']
  except requests.exceptions.RequestException as e:
    print(f"Error calling local Ollama API: {e}")
    return None


def enrich_data(data):
  import boto3
  from botocore.exceptions import ClientError

  # Create an Amazon Bedrock Runtime client.
  brt = boto3.client("bedrock-runtime")
  # Set the model ID, e.g., Amazon Titan Text G1 - Express.
  model_id = "amazon.titan-text-premier-v1:0"
  model_id = "amazon.titan-text-express-v1"
  # model_id = "amazon.nova-pro-v1:0"
  # Define the prompt for the model.


  # prompt = f'Eres un experto en crear jsons, y sabes de planes de entrenamientos. Dado el siguiete json que representa una sesión de entrenamiento, Debes analizarlo, interpretarlo y hacer un resumen de no mas de 3 líneas de qué hace. \n' \
  #          f'El json es el siguiente: "{data}" \n' \
  #          f'La parte de los segmentos es en formato ERG. ' \
  #          f'Tu respuesta debe ser también un JSON en el que debes agregar un elemento llamado "nivel de carga" que puede tener tres valores, donde 1 el mas suave, 2 es carga media, y 3 es intensidad mas alta.' \
  #          f'Además, debes agregar también un elemento llamado "tipo de entrenamiento" que puede ser "fuerza", "resistencia", "velocidad", "potencia", "umbral", "intervalos", "recuperación", "calentamiento", "enfriamiento", "técnica", "mixto", "otro". \n' \
  #          f'Además, el resumen lo debes hacer en español y almacenarlo en un campo "descripción_etreno". \n' \
  #          f'Repito, tu resuesta debe ser pura y exclusivamente en formato JSON. \n' \
  #          f'También debes calcular la distancia estimada del entreno y guardarla en el elemento "distanciaEstimada" en formato de texto. \n' \
  #          f'Un ejemplo de la salida que debes dar sería algo así: "{json_ejemplo}"'\
  #          f'La respuesta debe ser un texto JSON, no Python ni ninguna otra cosa, solo está permitido estructura JSON.'

  prompt = f'You are an expert in creating jsons, and you know about training plans. Given the following json that represents a training session, you must analyze it and interpret it.  \n' \
           f'The json is the following: "{data}". \n' \
           f'The part of the segments is in ERG format. ' \
           f'Your response must also be a JSON in which you must add an element called "load level" that can have three values, where 1 is the lightest, 2 is medium load, and 3 is highest intensity.' \
           f'In addition, you must also add an element called "training type" that can be "strength","endurance","speed","power","threshold","intervals","recovery","warm-up","cool-down","technique","mixed","other". \n' \
           f'In addition, you must also add an summary in Spanish, no more than 3 lines, and stored in a field "description_etreno". \n' \
           f'I repeat, your answer must be purely and exclusively in JSON format. \n' \
           f'An example of the output that you should give would be something like this: "{json_ejemplo}".' \
           f'The answer must be a JSON text, not Python, not description, not another thing, only JSON is alowed as response.' \
           f'Return only the final JSON. Do not use <think>, no reasoning. Just the pure JSON object.'

  print(f'Pregunta: {prompt}')

  # Format the request payload using the model's native structure.
  native_request = {
    "inputText": prompt,
    "textGenerationConfig": {
      "maxTokenCount": 1024,
      "temperature": 0.1,
      "topP": 0.1
    },
  }
  # Convert the native request to JSON.
  request = json.dumps(native_request)
  try:
    # Invoke the model with the request.
    response = brt.invoke_model(modelId=model_id, body=request)

  except (ClientError, Exception) as e:
    print(f"ERROR: Can't invoke '{model_id}'. Reason: {e}")
    exit(1)
  # Decode the response body.
  model_response = json.loads(response["body"].read())
  # Extract and print the response text.
  response_text = model_response["results"][0]["outputText"]
  print(f'respuesta: {response_text}')
  return response_text


if __name__ == '__main__':
  # por cada fichero .erg2 (json) se crea un documento en la colección workouts y se inserta en la mongoDB

  # Connect to MongoDB
  client = MongoClient('mongodb://root:example@172.19.0.3', 27017)
  db = client['workouts']
  collection = db['plans']

  # List all files in a directory
  directory = '/home/e049773/entrenos_erg2/'
  lista_archivos = os.listdir(directory)
  # desordenar la lista de archivos
  # lista_archivos.sort(key=lambda x: random())

  for filename in lista_archivos:
    # Check if file is .erg2
    if filename.endswith('.erg2'):
      # Open and read the .erg2 file as JSON
      with open(os.path.join(directory, filename), 'r') as file:
        data = json.load(file)
        if json.dumps(data).__contains__('run'):
          # print(data)
          print("Detectado RUN, no se inserta nada.")
        data_to_insert = {
          "id": get_max_id(collection) + 1,
          "tipo": "bike",
          "categoria": None,
          "zonaDominante": data.get('dominantZone', None),
          "titulo": data.get('title', None),
          "slug": [data.get('slug', None)],
          "tssEstimado": data.get('bikeStress', None),
          "tiempoEstimado": int(data.get('durationMinutes', 0) * 60),
          "distanciaEstimada": data.get('distance', None),
          "ifEstimado": data.get('intensity', None),
          "data": {
            "segments": data.get('segments', None),
          }
        }

        # enriched_data = enrich_data(data_to_insert)
        enriched_data = enrich_data_local('json-response_light', data_to_insert)
        print(f'enriched_data: {enriched_data}')
        # json_extraido = JsonExtractor.extract_valid_json(enriched_data)
        # print(f'Resultado1: {json_extraido}')
        patron = r'```json\s*(\{.*\})\s*```'
        try:
          resultado = re.search(patron, enriched_data, re.DOTALL)
          if resultado:
            json_extraido = resultado.group(1)
            json_extraido = json.loads(json_extraido)
            json_extraido["id"] = data_to_insert["id"]
            try :
              json_extraido["distanciaEstimada"] = int(34200 * int(json_extraido["tiempoEstimado"])/3600 * float(json_extraido["ifEstimado"]))
            except Exception as e:
              json_extraido["distanciaEstimada"] = 0

          print(f'json_extraido: {json_extraido}')
          # crea un archivo .json con el enriched_data
          with open(f'/home/e049773/Downloads/repos/erg_to_garmin_json/workouts/{filename}.json', 'w') as outfile:
            json.dump(json_extraido, outfile, indent = 2)

          # Insert the treated data into the MongoDB collection
          collection.insert_one(json_extraido)
        except Exception as e:
          # agregar a un fichero de texto en nombre del fichero, el enriched_data y el json_extraido y el error.

          time_error = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
          with open('/home/e049773/Downloads/repos/erg_to_garmin_json/error.log', 'a') as error_file:
            error_file.write(f'{time_error} - Error en el archivo {filename}: {e}\n')
            error_file.write(f'{time_error} - Enriched data: {enriched_data}\n')
            error_file.write(f'{time_error} - Json extraido: {json_extraido}\n')
            error_file.write(f'{time_error} - Error context: {e}\n')
          continue