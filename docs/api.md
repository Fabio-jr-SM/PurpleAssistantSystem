# API e rotas

As APIs abaixo são montadas pelo arquivo `purpleassistant/purpleassistant/urls.py`. Os endpoints do `assistantapi` usam Django REST Framework e atualmente estão liberados com `AllowAny`; a proteção de páginas HTML é feita por `login_required`.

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
