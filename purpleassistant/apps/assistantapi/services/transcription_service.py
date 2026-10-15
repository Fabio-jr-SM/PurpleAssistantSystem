from functools import lru_cache
from pathlib import Path
import subprocess

from django.conf import settings
from faster_whisper import WhisperModel

from apps.reportscontent.utils import create_log


@lru_cache(maxsize=1)
def get_transcription_model() -> WhisperModel:
    """Carrega o modelo uma vez e reutiliza-o nas próximas transcrições."""
    model_name = getattr(settings, "WHISPER_MODEL", "small")
    device = getattr(settings, "WHISPER_DEVICE", "cpu")
    compute_type = getattr(settings, "WHISPER_COMPUTE_TYPE", "int8")
    cpu_threads = getattr(settings, "WHISPER_CPU_THREADS", 4)

    create_log(
        type="info",
        source="AssistantAPI",
        message="Carregando modelo Faster-Whisper",
        details=(
            f"Modelo: {model_name} | Dispositivo: {device} | "
            f"Precisão: {compute_type} | Threads: {cpu_threads}"
        ),
    )

    return WhisperModel(
        model_name,
        device=device,
        compute_type=compute_type,
        cpu_threads=cpu_threads,
    )


def _audio_suffix(audio_file) -> str:
    extension = Path(audio_file.name or "").suffix.lower()
    if extension in {".webm", ".ogg", ".mp4", ".m4a", ".wav", ".mp3", ".flac"}:
        return extension

    content_type = (audio_file.content_type or "").split(";", 1)[0].lower()
    return {
        "audio/webm": ".webm",
        "audio/ogg": ".ogg",
        "audio/mp4": ".mp4",
        "audio/wav": ".wav",
        "audio/x-wav": ".wav",
        "audio/mpeg": ".mp3",
        "audio/flac": ".flac",
    }.get(content_type, ".webm")


def _convert_to_wav(source_path: Path, destination_path: Path) -> None:
    """Converte o upload do navegador para WAV PCM compatível com o Whisper."""
    try:
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(source_path),
                "-ac",
                "1",
                "-ar",
                "16000",
                "-c:a",
                "pcm_s16le",
                str(destination_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError as error:
        raise RuntimeError("FFmpeg não está instalado no servidor.") from error

    if result.returncode != 0 or not destination_path.exists():
        details = result.stderr.strip().splitlines()[-1] if result.stderr else "erro desconhecido"
        raise ValueError(f"Não foi possível converter o áudio para WAV: {details}")


def transcribe_audio(audio_file) -> str:
    """Transcreve áudio localmente com Faster-Whisper em português."""
    try:
        audio_bytes = audio_file.read()
        if not audio_bytes:
            raise ValueError("O arquivo de áudio está vazio.")

        mime_type = (audio_file.content_type or "audio/webm").split(";", 1)[0]
        if not mime_type.startswith("audio/"):
            raise ValueError("O arquivo enviado não é um formato de áudio válido.")

        create_log(
            type="info",
            source="AssistantAPI",
            message="Arquivo de áudio recebido para Faster-Whisper",
            details=f"Nome: {audio_file.name} | MIME: {mime_type} | Bytes: {len(audio_bytes)}",
        )

        media_root = Path(settings.MEDIA_ROOT)
        media_root.mkdir(parents=True, exist_ok=True)
        source_path = media_root / f"gravacao{_audio_suffix(audio_file)}"
        saved_path = media_root / "gravacao.wav"
        source_path.write_bytes(audio_bytes)
        _convert_to_wav(source_path, saved_path)
        if source_path != saved_path:
            source_path.unlink(missing_ok=True)

        create_log(
            type="info",
            source="AssistantAPI",
            message="Arquivo de audio salvo para transcricao",
            details=f"Caminho: media/gravacao.wav | Bytes: {saved_path.stat().st_size}",
        )

        model = get_transcription_model()
        segments, info = model.transcribe(
            str(saved_path),
            language="pt",
            task="transcribe",
            beam_size=getattr(settings, "WHISPER_BEAM_SIZE", 5),
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
            condition_on_previous_text=False,
            temperature=0.0,
            no_speech_threshold=0.6,
            log_prob_threshold=-1.0,
            compression_ratio_threshold=2.4,
        )

        text = " ".join(
            segment.text.strip()
            for segment in segments
            if segment.text and segment.text.strip()
        ).strip()

        if not text:
            raise ValueError(
                "Não foi possível identificar uma fala clara. "
                "Tente falar mais perto do microfone e grave novamente."
            )

        detected_language = getattr(info, "language", "pt")
        create_log(
            type="info",
            source="AssistantAPI",
            message="Áudio transcrito com Faster-Whisper",
            details=f"Idioma: {detected_language} | Texto: {text[:500]}",
        )
        return text

    except Exception as error:
        create_log(
            type="error",
            source="AssistantAPI",
            message="Erro na transcrição com Faster-Whisper",
            details=str(error),
        )
        raise
