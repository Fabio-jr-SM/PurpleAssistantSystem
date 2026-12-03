# apps/reconhecimento/views.py
import os
import uuid
from django.conf import settings
from django.contrib.auth import login
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from .services import reconhecer_pessoa


def iniciar_robo(request):
    """Renderiza a tela de inicialização do robô."""
    return render(request, 'real-time-face/real-time-face.html')


def _salvar_imagem_temporaria(imagem):
    """Salva a imagem recebida dentro do volume compartilhado com o deepface-api."""
    pasta_temp = os.path.join(settings.MEDIA_ROOT, 'tmp_reconhecimento')
    os.makedirs(pasta_temp, exist_ok=True)

    nome_arquivo = f"{uuid.uuid4().hex}.jpg"
    caminho_temp = os.path.join(pasta_temp, nome_arquivo)

    with open(caminho_temp, 'wb') as f:
        for chunk in imagem.chunks():
            f.write(chunk)

    return caminho_temp


def verificar_identidade(request):
    """
    Apenas IDENTIFICA quem está na câmera, sem autenticar.
    Útil para o robô reconhecer alguém sem necessariamente logar em sessão.
    Renderiza página HTML tradicional (form POST, recarrega a página).
    """
    resultado = None

    if request.method == 'POST':
        imagem = request.FILES.get('imagem_capturada')

        if imagem:
            caminho_temp = _salvar_imagem_temporaria(imagem)

            try:
                perfil, distancia = reconhecer_pessoa(caminho_temp)

                if perfil:
                    resultado = {
                        'sucesso': True,
                        'nome': perfil.user.get_full_name() or perfil.user.username,
                        'distancia': round(distancia, 3),
                    }
                else:
                    resultado = {
                        'sucesso': False,
                        'mensagem': 'Usuário não reconhecido.',
                    }
            finally:
                if os.path.exists(caminho_temp):
                    os.remove(caminho_temp)

    return render(request, 'reconhecimento/verificar.html', {'resultado': resultado})


def login_facial(request):
    """
    IDENTIFICA e AUTENTICA o usuário (cria sessão logada).
    Usado na tela de login, via AJAX (fetch), retorna JSON.
    """
    if request.method != 'POST':
        return JsonResponse({'sucesso': False, 'mensagem': 'Método não permitido.'}, status=405)

    imagem = request.FILES.get('imagem_capturada')

    if not imagem:
        return JsonResponse({'sucesso': False, 'mensagem': 'Nenhuma imagem recebida.'}, status=400)

    caminho_temp = _salvar_imagem_temporaria(imagem)

    try:
        perfil, distancia = reconhecer_pessoa(caminho_temp)

        if perfil is None:
            return JsonResponse({
                'sucesso': False,
                'mensagem': 'Rosto não reconhecido. Tente novamente ou use e-mail e senha.',
            })

        usuario = perfil.user

        if not usuario.is_active:
            return JsonResponse({
                'sucesso': False,
                'mensagem': 'Seu usuário está inativo. Contate o administrador.',
            })

        login(request, usuario)

        return JsonResponse({
            'sucesso': True,
            'nome': usuario.get_full_name() or usuario.username,
            'redirect_url': reverse('dashboard:dashboard'),
        })

    finally:
        if os.path.exists(caminho_temp):
            os.remove(caminho_temp)
