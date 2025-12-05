from typing import Optional
import logging
from azure.communication.messages import NotificationMessagesClient
from azure.communication.messages.models import TextNotificationContent
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from .llm import generate_response
from .cosmos import save_last_conversation_id, get_last_conversation_id

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods="GET",
    allow_headers=["*"]
)

class Conversation():
    def __init__(self, id, wsnumber, role, message, last_conv_id, image_url):
         self.id = id 
         self.wsnumber = wsnumber
         self.role = role
         self.message = message
         self.last_conv_id = last_conv_id
         self.image_url = image_url

conversation = [ 
    Conversation('id001', "+56966421948", "user", "hello I need help", '' , "https://aka.ms/albums-daprlogo"),
    Conversation('id002', "+56966421948", "system", "Yes what can I help you", 'id001' , "https://aka.ms/albums-daprlogo"),

]

@app.get("/")
def read_root():
    return {"Not Implemented": "Please use /conversation endpoint"}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn.error")

@app.get("/conversation")
def start_or_keep_conversation():
    logger.info(os.getenv("COMMUNICATION_CONNECTION_STRING"))
    logger.info(os.getenv("WHATSAPP_CHANNEL_ID"))
    return conversation



@app.post("/conversation")
async def start_or_keep_conversation(request: Request):
    body = await request.json()
    # Event Grid envía un array o un objeto
    events = body if isinstance(body, list) else [body]

    for event in events:
        logger.info("Received event: %s", event)  # log completo del evento
        # Validación de suscripción
        if event.get("eventType") == "Microsoft.EventGrid.SubscriptionValidationEvent":
            logger.info("Subscription validation event, code: %s", validation_code)
            validation_code = event.get("data", {}).get("validationCode")
            return JSONResponse(content={"validationResponse": validation_code})

        # Aquí procesas eventos normales
        mensaje = event.get("data", {}).get("content")
        numero = event.get("data", {}).get("from")
        if numero and not numero.startswith("+"):
            numero = f"+{numero}"
        logger.info("Mensaje recibido de %s: %s", numero, mensaje)  # log del mensaje recibido
        # Llamar LLM y enviar resultado por WhatsApp
        last_conv_id = await get_last_conversation_id(numero)
        logger.info("last conv id: %s", last_conv_id)
        last_conv_id, llm_resp = await generate_response(mensaje or "", last_conv_id=last_conv_id or "")
        logger.info("LLM respuesta para %s: %s, last conv id: %s", numero, llm_resp, last_conv_id)
        sendtowhatsapp(llm_resp, numero)
        await save_last_conversation_id(numero, last_conv_id)
    return {"status": "processed"}


def sendtowhatsapp(message: str, number: str):
    messaging_client = NotificationMessagesClient.from_connection_string(os.getenv("COMMUNICATION_CONNECTION_STRING"))
    text_options = TextNotificationContent(
        channel_registration_id=os.getenv("WHATSAPP_CHANNEL_ID"),
        to=[number],
        content=message,
    )
    message_responses = messaging_client.send(text_options)
    response = message_responses.receipts[0]
    logging.info("Message with message id {} was successful sent to {}"
                 .format(response.message_id, response.to))


