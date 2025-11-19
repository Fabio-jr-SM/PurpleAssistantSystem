from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from openai import OpenAI
from django.conf import settings

@login_required(login_url="users:login_page")
def dashboard(request):
    return render(request, 'dashboard/dashboard.html')


@login_required(login_url="users:login_page")
def chat_page(request):
    resposta = ""
    pergunta = ""

    if request.method == "POST":
        pergunta = request.POST.get("mensagem")

        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        # JSON igual ao que você montou manualmente
        res = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": pergunta}],
            temperature=0.7,
            max_tokens=40
        )

        resposta = res.choices[0].message.content
        print(resposta)

    return render(request, "dashboard/dashboard.html", {
        "pergunta": pergunta,
        "resposta": resposta
    })
