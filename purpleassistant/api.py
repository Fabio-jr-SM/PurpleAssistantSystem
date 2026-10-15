from flask import Flask, request, jsonify
from deepface import DeepFace

app = Flask(__name__)

MODELO_PADRAO = "Facenet512"
DETECTOR_PADRAO = "mtcnn"


@app.route("/health", methods=["GET"])
def health():
    """Rota simples para verificar se o serviço está no ar."""
    return jsonify({"status": "ok"})


@app.route("/represent", methods=["POST"])
def represent():
    """
    Recebe uma imagem e retorna o embedding facial.

    Body JSON aceito:
      {
        "img_path": "/app/media/foo.jpg",     # caminho de arquivo (preferido)
        "img": [[[...], [...]]],              # ou array numpy serializado
        "model_name": "Facenet512",           # opcional
        "detector_backend": "mtcnn"           # opcional
      }
    """
    data = request.get_json(silent=True) or {}

    img = data.get("img")
    img_path = data.get("img_path")
    model_name = data.get("model_name", MODELO_PADRAO)
    detector_backend = data.get("detector_backend", DETECTOR_PADRAO)

    if img is None and img_path is None:
        return jsonify({"error": "Envie 'img' ou 'img_path' no corpo da requisição"}), 400

    try:
        resultado = DeepFace.represent(
            img_path=img if img is not None else img_path,
            model_name=model_name,
            detector_backend=detector_backend,
            enforce_detection=True,
        )
    except ValueError as e:
        # DeepFace lança ValueError quando nenhum rosto é detectado
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Erro inesperado: {str(e)}"}), 500

    return jsonify({"embedding": resultado[0]["embedding"]})


@app.route("/verify", methods=["POST"])
def verify():
    """
    Compara duas imagens e diz se são a mesma pessoa.

    Body JSON:
      {
        "img1_path": "/app/media/a.jpg",
        "img2_path": "/app/media/b.jpg",
        "model_name": "Facenet512",        # opcional
        "detector_backend": "mtcnn"        # opcional
      }
    """
    data = request.get_json(silent=True) or {}

    img1_path = data.get("img1_path")
    img2_path = data.get("img2_path")
    model_name = data.get("model_name", MODELO_PADRAO)
    detector_backend = data.get("detector_backend", DETECTOR_PADRAO)

    if not img1_path or not img2_path:
        return jsonify({"error": "Envie 'img1_path' e 'img2_path'"}), 400

    try:
        resultado = DeepFace.verify(
            img1_path=img1_path,
            img2_path=img2_path,
            model_name=model_name,
            detector_backend=detector_backend,
            enforce_detection=True,
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Erro inesperado: {str(e)}"}), 500

    return jsonify(resultado)


if __name__ == "__main__":
    # host 0.0.0.0 para aceitar conexões de fora do container
    # port 5001 para bater com o docker-compose.yml
    app.run(host="0.0.0.0", port=5001)