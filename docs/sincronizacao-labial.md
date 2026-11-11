# Sincronização labial do Gemini Live

## Arquitetura

O áudio de resposta continua sendo reproduzido exclusivamente no navegador. O
ESP32 recebe somente a intensidade normalizada da saída de áudio e movimenta o
servo conectado ao GPIO 33.

```mermaid
flowchart LR
    Gemini[Gemini Live PCM 24 kHz] --> Source[AudioBufferSourceNode]
    Source --> Analyzer[AnalyserNode / RMS]
    Analyzer --> Computer[AudioContext.destination]
    Analyzer --> Normalize[Suavização + normalização 0..1]
    Normalize --> BrowserWS[Browser WebSocket autenticado]
    BrowserWS --> Channels[Django Channels / ASGI]
    Channels --> DeviceWS[ESP32 WebSocket]
    DeviceWS --> Servo[Servo GPIO 33]
```

O microfone do usuário não participa da análise da boca. A intensidade é
calculada no mesmo `AnalyserNode` conectado ao caminho que chega ao alto-falante
do computador. O navegador envia no máximo 25 atualizações por segundo.

## WebSockets

| Endpoint | Função |
|---|---|
| `/ws/live/mouth/?device=purple-esp32` | Canal autenticado do navegador |
| `/ws/esp32/?device=purple-esp32&token=...` | Canal autenticado do ESP32 |

Mensagem encaminhada ao dispositivo:

```json
{"type":"mouth","value":0.35}
```

O valor é limitado entre `0.0` e `1.0`. Estados de silêncio, interrupção,
falha, encerramento e perda de conexão enviam `0.0` e fecham a boca.

## Configuração

No `.env` do Django:

```env
ESP32_WS_TOKEN=gere-um-token-exclusivo-para-o-dispositivo
ESP32_MOUTH_DEVICE_ID=purple-esp32
```

No firmware, configure o mesmo token, o IP do servidor e a porta WebSocket.
Nunca use `GEMINI_API_KEY` no firmware ou no navegador.

O firmware atualizado está em
`arduino code/movimento_motor_e_voz/movimento_motor_e_voz.ino`. Ele usa a
biblioteca `WebSockets` de Links2004, mantém Wi-FiManager, PWM de 50 Hz e GPIO
33, e não depende de MP3/WAV.

## Channel layer

O projeto usa `InMemoryChannelLayer`, suficiente para a execução atual em um
único processo. Para múltiplos workers ou réplicas, configure Redis e
`channels_redis` antes de distribuir a aplicação.

## Testes físicos

1. Inicie Django com `ESP32_WS_TOKEN` configurado.
2. Grave o firmware após ajustar `DJANGO_HOST` e o token.
3. Confirme no Serial Monitor a conexão WebSocket e o registro do dispositivo.
4. Inicie uma sessão Gemini Live e observe comandos `mouth` no diagnóstico.
5. Fale como usuário: a boca deve permanecer fechada.
6. Aguarde a resposta da assistente: o servo deve acompanhar a intensidade.
7. Interrompa ou encerre: o servo deve retornar a 40 graus.
