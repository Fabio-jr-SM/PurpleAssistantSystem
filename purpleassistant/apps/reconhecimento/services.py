# apps/reconhecimento/services.py
import os
import numpy as np
import requests

MODELO = "Facenet512"
DETECTOR = "mtcnn"
LIMIAR = 0.30  # ajuste conforme sua calibração

DEEPFACE_API_URL = os.environ.get("DEEPFACE_API_URL", "http://deepface-api:5001")
TIMEOUT = 120  # segundos


def calcular_distancia_cosseno(a, b):
    a = np.array(a)
    b = np.array(b)
    return 1 - (np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def gerar_embedding(caminho_ou_array_imagem):
    """
    Envia a imagem para o microserviço DeepFace e recebe o embedding de volta.
    Aceita tanto um caminho de arquivo (str) quanto um array numpy.
    """
    if isinstance(caminho_ou_array_imagem, np.ndarray):
        payload = {
            "img": caminho_ou_array_imagem.tolist(),
            "model_name": MODELO,
            "detector_backend": DETECTOR,
        }
    else:
        payload = {
            "img_path": caminho_ou_array_imagem,
            "model_name": MODELO,
            "detector_backend": DETECTOR,
        }

    response = requests.post(
        f"{DEEPFACE_API_URL}/represent",
        json=payload,
        timeout=TIMEOUT,
    )

    if response.status_code == 400:
        raise ValueError("Nenhum rosto detectado na imagem")

    response.raise_for_status()
    data = response.json()

    # DEBUG TEMPORÁRIO: mostra o formato cru da resposta da API
    print(f"[DEBUG] Resposta bruta da API /represent: {data}")

    return data["embedding"]


def reconhecer_pessoa(caminho_ou_array_imagem):
    from apps.users.models import Profile  # import local evita import circular

    try:
        embedding_atual = gerar_embedding(caminho_ou_array_imagem)
    except ValueError:
        return None, None  # nenhum rosto detectado na imagem enviada

    melhor_perfil = None
    menor_distancia = float("inf")

    perfis = Profile.objects.exclude(face_embedding__isnull=True).exclude(face_embedding='')
    print(f"[DEBUG] Total de perfis com embedding cadastrado: {perfis.count()}")

    for perfil in perfis:
        embedding_salvo = perfil.get_face_embedding()
        if embedding_salvo is None:
            continue

        distancia = calcular_distancia_cosseno(embedding_atual, embedding_salvo)
        print(f"[DEBUG] Comparando com {perfil.user.username}: distância = {distancia:.4f} (limiar={LIMIAR})")

        if distancia < LIMIAR and distancia < menor_distancia:
            menor_distancia = distancia
            melhor_perfil = perfil

    return melhor_perfil, menor_distancia