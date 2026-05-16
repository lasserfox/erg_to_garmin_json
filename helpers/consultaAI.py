import boto3
import json
from botocore.exceptions import ClientError
from botocore.config import Config

def invoke_anthropic_model(context, params, model_id):
  config = Config(
    connect_timeout=10,
    read_timeout=300,  # aumentalo si la llamada tarda en responder
  )
  # Create an Amazon Bedrock Runtime client.
  brt = boto3.client("bedrock-runtime",config=config)

  # Set the model ID.
  # model_id = "us.anthropic.claude-3-7-sonnet-20250219-v1:0"

  native_request = {
    "anthropic_version": "bedrock-2023-05-31",
    "max_tokens": params['maxTokenCount'],
    "temperature": params['temperature'],
    "messages": [
      {
        "role": "user",
        "content": [{"type": "text", "text": context}],
      }
    ],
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
  response_text = model_response["content"][0]["text"]
  return response_text


def invoke_titan_model(context, params, model_id):
  brt = boto3.client("bedrock-runtime")

  native_request = {
    "inputText": context,
    "textGenerationConfig": {
      "maxTokenCount": params['model']['parameters']['max_tokens'],
      "temperature": params['model']['parameters']['temperature'],
      "topP": params['model']['parameters']['top_p']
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
  return response_text

def invoke_nova_model(context, params, model_id):
  brt = boto3.client("bedrock-runtime")

  native_request = {
    "inferenceConfig": {
      "max_new_tokens": params['model']['parameters']['max_tokens'],
    },
    "messages": [
      {
        "role": "user",
        "content": [
          {
            "text": context
          }
        ]
      }
    ]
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
  model_response = json.loads(response['body']._raw_stream.data)
  # Extract and print the response text.
  response_text = model_response['output']['message']['content'][0]['text']
  return response_text