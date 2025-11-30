import logging
from openai import OpenAI
from django.conf import settings

logger = logging.getLogger(__name__)

client = OpenAI(api_key=settings.OPENAI_API_KEY)

def ask_chatgpt(prompt: str) -> str:
    try:
        logger.info("Enviando prompt ao ChatGPT")
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            #max_tokens=1000
        )
        texto = response.choices[0].message["content"]
        logger.info("Resposta recebida com sucesso")
        return texto

    except Exception as e:
        logger.error(f"Erro ao consultar OpenAI: {e}")
        return "Erro ao consultar a IA."
