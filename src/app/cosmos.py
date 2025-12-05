import os
import logging
from azure.cosmos import CosmosClient, PartitionKey

logger = logging.getLogger("uvicorn.error")

# Inicializar cliente Cosmos
cosmos_client = CosmosClient(
    url=os.getenv("COSMOS_ENDPOINT"),
    credential=os.getenv("COSMOS_KEY")
)

DATABASE_NAME = "panes"
CONTAINER_NAME = "lastconversation"

def init_cosmos():
    """Inicializa la base de datos y contenedor en Cosmos"""
    try:
        db = cosmos_client.create_database_if_not_exists(id=DATABASE_NAME)
        container = db.create_container_if_not_exists(
            id=CONTAINER_NAME,
            partition_key=PartitionKey(path="/numero")
        )
        logger.info("Cosmos DB inicializado correctamente")
        return container
    except Exception as e:
        logger.exception("Error inicializando Cosmos DB: %s", e)
        return None

container = init_cosmos()

async def save_last_conversation_id(numero: str, conversation_id: str):
    """Guarda el último conversation_id para un número"""
    if not container:
        logger.error("Contenedor Cosmos no disponible")
        return None
    
    try:
        doc = {
            "id": numero,
            "numero": numero,
            "last_conversation_id": conversation_id
        }
        container.upsert_item(body=doc)
        logger.info("Último conversation_id guardado para %s: %s", numero, conversation_id)
        return conversation_id
    except Exception as e:
        logger.exception("Error guardando en Cosmos: %s", e)
        return None

async def get_last_conversation_id(numero: str):
    """Obtiene el último conversation_id para un número"""
    if not container:
        return None
    
    try:
        item = container.read_item(item=numero, partition_key=numero)
        conv_id = item.get("last_conversation_id")
        logger.info("Último conversation_id obtenido para %s: %s", numero, conv_id)
        return conv_id
    except Exception as e:
        logger.info("No hay conversation_id previo para %s", numero)
        return None