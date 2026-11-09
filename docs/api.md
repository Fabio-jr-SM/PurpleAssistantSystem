# API e rotas

As APIs abaixo são montadas pelo arquivo `purpleassistant/purpleassistant/urls.py`. Os endpoints Live exigem autenticação; alguns endpoints legados permanecem explicitamente públicos por compatibilidade.

## Live Interaction

Os endpoints Live exigem usuário autenticado. A identidade usada na persistência sempre vem de `request.user`; o navegador nunca envia um identificador de usuário.

O Live Interaction Ã© ativado dentro de `/talk/`. O navegador solicita um token efÃªmero ao Django e, depois, abre o WebSocket diretamente com o Gemini Live. O backend nÃ£o recebe o fluxo contÃ­nuo de Ã¡udio.

```mermaid
sequenceDiagram
    participant Browser as talk.js
    participant API as Django REST
    participant Gemini as Gemini Live
    participant DB as InteractionHistory

    Browser->>API: POST /assistantapi/live/token/
    API->>Gemini: Cria token efÃªmero restrito ao modelo
    Gemini-->>API: token.name
    API-->>Browser: {token}
    Browser->>Gemini: WSS BidiGenerateContentConstrained
    Browser->>Gemini: realtimeInput.audio (PCM 16 kHz)
    Gemini-->>Browser: input/output transcription + PCM 24 kHz
    Browser->>API: POST /assistantapi/live/interaction/
    API->>DB: Salva question, response e duration
```

### `POST /assistantapi/live/token/`

Exige usuÃ¡rio autenticado. Retorna um token de uso Ãºnico e curta duraÃ§Ã£o para o modelo `gemini-3.8-live`.

Resposta:

```json
{"token": "token-efemero"}
```

O token nÃ£o substitui a autenticaÃ§Ã£o da aplicaÃ§Ã£o e nÃ£o deve ser armazenado no banco ou em logs.

### `POST /assistantapi/live/interaction/`

Persiste um turno concluÃ­do no mesmo `InteractionHistory` usado pelo chat textual.

Payload:

```json
{
  "question": "Quais sÃ£o os prÃ³ximos passos?",
  "response": "Vamos revisar os indicadores.",
  "duration": 4.2
}
```

Resposta `201`:

```json
{"status": "success", "interaction_id": 123}
```

O frontend só inicia a captura depois de receber `setupComplete`. O áudio de entrada é PCM mono de 16 kHz em blocos de 20 ms; a saída é PCM mono de 24 kHz. O cliente aplica limite de `bufferedAmount`, trata `interrupted` e `turnComplete`, mantém estado por turno e usa uma única tentativa de reconexão com session resumption.

### `POST /assistantapi/live/event/`

Recebe eventos sanitizados do navegador para auditoria da sessão: microfone, token, WebSocket, `setupComplete`, áudio, transcrição, interrupções e persistência. O endpoint exige autenticação e remove valores no formato `access_token=...` antes de gravar em `SystemLog`, usando a fonte `Gemini Live`.

As métricas de diagnóstico só são escritas quando `window.PURPLE_DEBUG_LIVE === true`: solicitação do microfone, token, WebSocket, `setupComplete`, primeiro áudio/transcrição e fim do turno. Tokens e dados sensíveis não são registrados.

## Assistant API

### `POST /assistantapi/ask/`

Processa uma pergunta, gera a resposta, cria o TTS, salva `ESP32Audio` e retorna a URL do áudio.

```json
{"question": "Qual é o status do sistema?"}
```

Resposta de sucesso:

```json
{"question": "Qual é o status do sistema?", "answer": "...", "audio_url": "http://host/media/tts_x.wav"}
```

### `POST /assistantapi/transcribe/`

Recebe `multipart/form-data` com o campo `audio`. O navegador normalmente envia `audio/webm`.

Resposta de sucesso:

```json
{"status": "ok", "text": "texto reconhecido"}
```

### `POST /assistantapi/generate/`

Recebe JSON com `text` e retorna o arquivo TTS:

```json
{"text": "Mensagem para ser falada"}
```

Resposta:

```json
{"url": "http://host/media/tts_x.wav"}
```

### `GET /assistantapi/esp32/latest-audio/`

Busca o áudio mais recente ainda não entregue. Ao entregar, marca o registro como `delivered=True`.

Sem áudio pendente:

```json
{"status": "no_audio"}
```

## Status de rede

### `POST /networkconfig/status/update/`

Endpoint usado pelo ESP32. Envia JSON, por exemplo:

```json
{"ip": "192.168.1.50", "signal": "-55 dBm"}
```

### `GET /networkconfig/status/get/`

Exige login e retorna `online`, `offline` ou `unknown`, considerando os últimos 10 segundos.

### `GET /networkconfig/status/api/`

Retorna os registros de `DeviceStatus`.

## Histórico e usuários

- `GET /history/api/` retorna interações em JSON.
- `GET /login/api/users/` retorna usuários em JSON.

Essas APIs devem receber autenticação e filtragem por usuário antes de serem expostas em produção.

## Status e erros

- `200`: operação concluída.
- `400`: payload ausente, vazio ou inválido.
- `403`: falha de CSRF/autorização da requisição.
- `500`: erro interno ou falha no provedor de IA/TTS.

Falhas e sucessos relevantes são registrados em `SystemLog`.
