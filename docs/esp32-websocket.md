# ESP32-C3 em tempo real

O endpoint persistente é `ws://HOST:8000/ws/esp32/?device=purple-esp32&token=...`. O token é configurado no backend por `ESP32_WS_TOKEN`; não o versione no firmware.

## Protocolo v1

Mensagens de controle são texto JSON. Áudio é sempre um frame WebSocket binário separado, sem cabeçalho JSON.

- `device_connected`: enviado pelo ESP32 após conectar; o servidor responde `ready`.
- `audio_start`: inicia uma captura com `session_id`, `format: pcm_s16le`, `sample_rate: 16000`, `channels: 1`.
- Frames binários seguintes: PCM little-endian, 16-bit, mono, 16 kHz, até 4096 bytes por frame.
- `audio_end`: encerra a captura. O servidor responde `processing`, `response_text`, `playback_start`, frames binários e `playback_end`.
- `ping`/`pong`: teste de conexão.
- `error`: falha protocolar ou de processamento; depois de erro de áudio o dispositivo deve limpar o buffer e voltar a `IDLE`.

O áudio de saída é PCM little-endian, 16-bit, mono, 24 kHz, compatível com o MAX98357A. O dispositivo não baixa nem armazena o WAV inteiro: o backend lê o WAV TTS existente e transmite somente os frames PCM.

## Estados e limitação do C3

O backend aceita uma captura por vez: `CONNECTED/IDLE -> CAPTURING -> PROCESSING -> PLAYING -> IDLE`. Durante `PLAYING`, a entrada é suspensa porque o ESP32-C3 possui um único controlador I2S utilizável neste projeto; entrada 16 kHz e saída 24 kHz exigiriam clocks independentes.

O firmware configura o microfone em 32-bit I2S e converte cada amostra para PCM16. `MIC_SHIFT` está parametrizado porque o modelo exato não foi identificado; o valor inicial 14 segue o sketch existente para INMP441/compatíveis e deve ser ajustado após medir o módulo real.

Microfone: SCK GPIO4, WS GPIO5, SD GPIO6, L/R em GND.

MAX98357A: BCLK GPIO7, LRC GPIO8, DIN GPIO9, VIN em 5 V e GND comum.

## Execução

1. Em `purpleassistant/.env`, defina `GEMINI_API_KEY` e um valor aleatório para `ESP32_WS_TOKEN`.
2. Mantenha a porta `8000` publicada pelo Docker e use no firmware o IP da máquina host na LAN; nunca use `localhost`.
3. Copie `secrets.example.h` para `secrets.h`, preencha Wi-Fi, IP e o mesmo token, compile com Arduino-ESP32 que forneça `ESP_I2S.h` e grave o sketch.
