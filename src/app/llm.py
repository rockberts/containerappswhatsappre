import os
import logging
import asyncio
from openai import AzureOpenAI
from dotenv import load_dotenv
load_dotenv()


logger = logging.getLogger("uvicorn.error")

client = AzureOpenAI(
    api_key=os.getenv("azure-api-key"),
    api_version=os.getenv("azure-api-version"),
    azure_endpoint=os.getenv("azure-endpoint"),
)
model = os.getenv("azure-deployment-name")


def _call_responses_sync(prompt: str, model: str = "gpt-4o-mini", temperature: float = 0.7, last_conv_id: str = "") -> tuple[str, str]:
    if last_conv_id == "":
        resp = client.responses.create(
        model=model,
        input=prompt,
        temperature=temperature,
        )
    else:
        resp = client.responses.create(
        model=model,
        input=prompt,
        temperature=temperature,
        previous_response_id=last_conv_id
        )

    # Intentar extraer texto de varias formas según la respuesta
    if getattr(resp, "output_text", None):
        return getattr(resp, "id", ""), resp.output_text
    out_parts = []
    for item in getattr(resp, "output", []) or []:
        if item.get("type") == "output_text":
            out_parts.append(item.get("text", ""))
        # fallback si la estructura es distinta
        if item.get("type") == "message":
            for c in item.get("content", []):
                if c.get("type") == "output_text":
                    out_parts.append(c.get("text", ""))
    return getattr(resp, "id", ""), "".join(out_parts).strip()

async def generate_response(prompt: str, model: str = model, temperature: float = 0.7, last_conv_id: str = "") -> tuple[str, str]:
    try:
        return await asyncio.to_thread(_call_responses_sync, prompt, model, temperature, last_conv_id)
    except Exception as e:
        logger.exception("Error llamando al LLM: %s", e)
        return "", ""