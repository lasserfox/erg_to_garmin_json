import json
from datetime import datetime
def generate_garconnect_warmup(json_warmup):
  return True

def generate_garconnect_main_part(json_main_part):
  return True

def generate_garconnect_cooldown(json_cooldown):
  return True

def generate_garconnect_workout(json_workout):
  sport = json_workout.get('tipo_deporte',None)
  if sport:
    sport= sport.lower()
  with open(f'../templates/template-workout-{sport}.json') as t:
    t_data = t.read()
  template = json.loads(t_data)
  template['workoutName'] = json_workout.get('titulo','Sesión de entrenamiento')
  template['description'] = json_workout.get('objetivo', 'Descripción')
  now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S.0")
  template['createdDate'] = now
  template['updatedDate'] = now


  print(template)
  return True