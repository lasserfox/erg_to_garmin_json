import json
import numpy as np
import pandas as pd
if __name__ == '__main__':
    file_path = '/home/e049773/instalaciones/goldencheetah/trains/2022-09-19_RodilloAer.erg'
    '''
    falta mirar lo de los comentarios y en este caso no se paza a zonas sino que se 
    deja como wattios. Pero para esto hace falta crear un nuevo template en garmin.
    '''
    file_path = '/home/e049773/Downloads/repos/erg_to_garmin_json/workouts/2022-09-26_RodilloVel.erg'

    with open(file_path) as f:
        content = f.read()

    header = content.split('[COURSE HEADER]')[1].split('[END COURSE HEADER]')[0].strip()
    data = content.split('[COURSE DATA]')[1].split('[END COURSE DATA]')[0].strip()
    zone_factor_correction = 2

    lista=np.fromstring(data, dtype=float, sep='\t')
    lista=lista.reshape(int(len(lista)/2),2)
    # print(f'lista: {lista}')
    time = np.unique(lista[:, 0])
    time = time[time != 0]
    power_values = lista[:, 1]


    power_values_to_zone = np.asarray(pd.factorize(pd.Series(lista[:,1])),dtype=object)
    power_values_to_zone[0] = power_values_to_zone[0]+zone_factor_correction
    # print(f'power_values_to_zone: {power_values_to_zone}')
    power_zones = power_values_to_zone[0]

    print(f'power_values_zone: {power_zones}')
    reduced_power_zones = []
    first=True
    z_ant = 0
    for _,i in enumerate(power_zones):
        if first or (z_ant == i):
            first=False
            pass
        else:
            reduced_power_zones.append(int(power_zones[_]))
            z_ant = i

    time = time.tolist()
    power_zones = reduced_power_zones
    # print(f'time: {time}, {type(time)} {type(time[0])}')
    # print(f'power_zones: {power_zones} {type(power_zones)} {type(power_zones[0])}')
    time = [10,100,10]
    power_zones = [2,3,2]
    hr_zones = [2, 3, 2]
    # print(f'time: {time}, {type(time)} {type(time[0])}')
    # print(f'power_zones: {power_zones} {type(power_zones)} {type(power_zones[0])}')

    name = header.split('DESCRIPTION =')[1].split('\n')[0].strip()
    file_name = header.split('FILE NAME =')[1].split('.')[0].strip()
    with open('templates/template-workout-bike.json') as t:
        t_data= t.read()
    template = json.loads(t_data)
    template['workoutName'] = name
    template['estimatedDurationInSecs'] = time[-1]*60

    with open('templates/template-step.json') as t:
        t_data = t.read()

    list_steps=[]
    for _,zone_number in enumerate(power_zones):
        new_step = {
          "type": "ExecutableStepDTO",
          "stepId": None,
          "stepOrder": 1,
          "stepType": {
            "stepTypeId": 1,
            "stepTypeKey": "${step_name}",
            "displayOrder": 1
          },
          "childStepId": None,
          "description": None,
          "endCondition": {
            "conditionTypeId": 2,
            "conditionTypeKey": "time",
            "displayOrder": 2,
            "displayable": True
          },
          "endConditionValue": float(time[_]*60),
          "preferredEndConditionUnit": None,
          "endConditionCompare": None,
          "targetType": {
            "workoutTargetTypeId": 2,
            "workoutTargetTypeKey": "power.zone",
            "displayOrder": 2
          },
          "targetValueOne": None,
          "targetValueTwo": None,
          "targetValueUnit": None,
          "zoneNumber": 2,
          "secondaryTargetType": {
            "workoutTargetTypeId": 1,
            "workoutTargetTypeKey": "no.target",
            "displayOrder": 1
          },
          "secondaryTargetValueOne": None,
          "secondaryTargetValueTwo": None,
          "secondaryTargetValueUnit": None,
          "secondaryZoneNumber": None,
          "endConditionZone": None,
          "strokeType": {
            "strokeTypeId": None,
            "strokeTypeKey": None,
            "displayOrder": None
          },
          "equipmentType": {
            "equipmentTypeId": None,
            "equipmentTypeKey": None,
            "displayOrder": None
          },
          "category": None,
          "exerciseName": None,
          "workoutProvider": None,
          "providerExerciseSourceId": None,
          "weightValue": None,
          "weightUnit": None
        }

        new_step['stepOrder'] = _+1
        # new_step['stepId'] = _
        new_step['zoneNumber'] = zone_number

        if _ == 0:
            new_step['stepType']['stepTypeKey'] = 'warmup'
            new_step['stepType']['stepTypeId'] = 1
            new_step['stepType']['displayOrder'] = 1
        elif _ == len(power_zones)-1:
            new_step['stepType']['stepTypeKey'] = 'cooldown'
            new_step['endConditionValue'] =float((time[_]-time[_-1])*60)
            new_step['stepType']['stepTypeId'] = 2
            new_step['stepType']['displayOrder'] = 2
        else:
            new_step['stepType']['stepTypeKey'] = 'interval'
            new_step['endConditionValue'] =float((time[_]-time[_-1])*60)
            new_step['stepType']['stepTypeId'] = 3
            new_step['stepType']['displayOrder'] = 3
        list_steps.append(new_step)

    last_step = json.loads(t_data)
    last_step['stepOrder'] = len(power_zones)
    list_steps.append(last_step)

    template['workoutSegments'][0]['workoutSteps']=list_steps
    json_object = json.dumps(template, indent=4)
    with open(f'{file_name}.json', "w") as outfile:
        outfile.write(json_object)