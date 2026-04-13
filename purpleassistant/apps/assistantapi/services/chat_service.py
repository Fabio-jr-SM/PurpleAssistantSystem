from django.conf import settings
from openai import OpenAI
from apps.reportscontent.utils import create_log



def ask_chatgpt(question: str) -> str:
    try:
        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        res = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": question}]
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
