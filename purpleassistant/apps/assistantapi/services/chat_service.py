from django.conf import settings
from openai import OpenAI
from apps.reportscontent.utils import create_log

def ask_chatgpt(question: str) -> str:
    try:
        client = OpenAI(
            api_key=settings.GEMINI_API_KEY,
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
        )

        res = client.chat.completions.create(
            model="gemini-3.8-flash",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Você é Purple, um assistente pessoal de voz. "
                        "Responda em português do Brasil. "
                        "Seja natural, direto e conciso, pois sua resposta "
                        "será convertida em áudio."
                        "Você foi criada para auxiliar crianças em sala de aula"
                    )
                },
                {
                    "role": "user",
                    "content": question
                }
            ]
        )

        answer = res.choices[0].message.content

        create_log(
            type="info",
            source="AssistantAPI",
            message="ChatGPT respondeu com sucesso",
            details=f"Pergunta: {question} | Resposta: {answer[:100]}"
        )

        return answer

    except Exception as e:
        create_log(
            type="error",
            source="AssistantAPI",
            message="Erro ao consultar ChatGPT",
            details=str(e)
        )

        return "Erro ao gerar resposta."