# Integração com ESP32

## Papel do dispositivo

O ESP32 envia seu status ao Django e consulta se existe uma resposta de áudio pendente. O backend não mantém uma conexão persistente: o modelo atual usa polling HTTP.

## Fluxo de entrega

```mermaid
stateDiagram-v2
    [*] --> SemAudio
    SemAudio --> SemAudio: GET /esp32/latest-audio/\nstatus=no_audio
    SemAudio --> Pendente: resposta TTS criada
    Pendente --> Entregue: ESP32 consulta áudio
    Entregue --> SemAudio: delivered=true
    Pendente --> Erro: falha HTTP ou armazenamento
    Erro --> Pendente: nova tentativa do dispositivo
```

## Endpoints do dispositivo

1. `POST /networkconfig/status/update/` para heartbeat/status.
2. `GET /assistantapi/esp32/latest-audio/` para buscar áudio.

O backend retorna `audio_url` e `text`. O ESP32 deve baixar o arquivo WAV a partir de `audio_url` e reproduzi-lo no hardware de áudio conectado.

## Rede

- O ESP32 e o computador que executa Django devem estar acessíveis na mesma rede, ou o host deve ser exposto de forma segura.
- Não use `127.0.0.1` como endereço do servidor no firmware quando o dispositivo estiver em outro equipamento.
- Em produção, adicione autenticação ao dispositivo e HTTPS.

## Código embarcado

Os sketches existentes ficam em [`arduino code/`](../arduino%20code/). Eles são exemplos/experimentos e devem ser conferidos contra os endpoints atuais antes de gravação no dispositivo.
