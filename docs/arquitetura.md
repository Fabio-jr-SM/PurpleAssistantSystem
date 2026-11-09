# Arquitetura

## Visão em camadas

```mermaid
flowchart TB
    subgraph presentation[Apresentação]
        Templates[Templates Django]
        JS[JavaScript: talk.js, dashboard.js, networkconfig.js]
        CSS[CSS estático]
    end
    subgraph application[Aplicação Django]
        URLs[URLs raiz e URLs das apps]
        Views[Views autenticadas e APIs DRF]
        Services[Serviços: chat, TTS, transcrição, ESP32]
        Models[Models Django]
    end
    subgraph infrastructure[Infraestrutura]
        DB[(SQLite)]
        Media[(MEDIA_ROOT)]
        Gemini[Google Gemini API: chat e TTS]
        Whisper[Faster-Whisper local: STT]
        Device[ESP32]
    end
    Templates --> JS
    JS --> URLs
    URLs --> Views
    Views --> Services
    Views --> Models
    Services --> Gemini
    Services --> Whisper
    Services --> Device
    Models --> DB
    Services --> Media
```

## Componentes

| Componente | Responsabilidade |
|---|---|
| `core` | Página inicial e ponto de entrada da aplicação. |
| `users` | Login, logout, perfis, papéis e administração de usuários. |
| `talk` | Renderiza as conversas agrupadas por data. O JavaScript envia mensagens e áudio. |
| `dashboard` | Exibe métricas, gráficos, última interação e logs recentes. |
| `history` | Lista interações do usuário e oferece API de histórico. |
| `assistantapi` | Processa chat, TTS, STT e entrega de áudio ao ESP32. |
| `networkconfig` | Recebe status do ESP32 e informa estado do dispositivo à interface. |
| `reportscontent` | Consulta `SystemLog` e exibe/exporta logs para administradores. |

## Live Interaction dentro da Conversa

O Live Interaction reutiliza a tela `talk`, o mesmo painel de mensagens e o mesmo modelo `InteractionHistory`. Ele nÃ£o cria uma rota de navegaÃ§Ã£o ou uma sessÃ£o de histÃ³rico paralela.

```mermaid
flowchart LR
    UI[Campo de mensagem em talk.html] --> JS[talk.js]
    JS -->|POST autenticado| TOKEN[/assistantapi/live/token/]
    TOKEN --> SDK[google-genai no Django]
    SDK -->|token efÃªmero| JS
    JS -->|WSS direto| LIVE[Gemini Live - gemini-3.8-live]
    LIVE -->|PCM 24 kHz + transcriÃ§Ã£o| JS
    JS -->|turno final| SAVE[/assistantapi/live/interaction/]
    SAVE --> HISTORY[(InteractionHistory)]
```

### Fluxo de estados

```mermaid
stateDiagram-v2
    Inativo --> Conectando: botÃ£o de microfone
    Conectando --> Ouvindo: setupComplete
    Conectando --> Erro: permissÃ£o/conexÃ£o
    Ouvindo --> Transcrevendo: interimInputTranscription
    Transcrevendo --> Processando: inputTranscription
    Processando --> Falando: outputTranscription/modelTurn
    Falando --> Ouvindo: turnComplete
    Ouvindo --> Encerrado: usuÃ¡rio encerra
    Falando --> Encerrado: interrupÃ§Ã£o
    Erro --> Inativo: tentar novamente
    Encerrado --> Inativo: modo texto
```

O frontend converte o microfone para PCM mono de 16 kHz antes do envio. Os frames de resposta sÃ£o PCM mono de 24 kHz e sÃ£o colocados em uma fila de reproduÃ§Ã£o no `AudioContext`. A conexÃ£o direta do navegador ao Gemini evita o proxy de cada bloco pelo Django; o backend participa apenas da emissÃ£o do token e da persistÃªncia do turno.

## Fluxo de uma conversa por texto

```mermaid
sequenceDiagram
    actor User as Usuário
    participant Talk as talk.js
    participant Django as dashboard/chat ou assistantapi
    participant Gemini as Gemini
    participant DB as Banco
    participant TTS as Serviço TTS
    participant ESP as ESP32

    User->>Talk: Envia texto
    Talk->>Django: POST /assistantapi/ask/
    Django->>Gemini: Solicita resposta
    Gemini-->>Django: Texto da resposta
    Django->>TTS: Converte texto em WAV
    TTS-->>Django: Caminho em media/
    Django->>DB: Salva ESP32Audio e logs
    Django-->>Talk: Resposta + audio_url
    ESP->>Django: GET /assistantapi/esp32/latest-audio/
    Django-->>ESP: URL do áudio e texto
```

## Fluxo de áudio enviado pelo usuário

```mermaid
sequenceDiagram
    actor User as Usuário
    participant Browser as talk.js / MediaRecorder
    participant API as POST /assistantapi/transcribe/
    participant Gemini as Gemini
    participant Chat as POST /assistantapi/ask/

    User->>Browser: Pressiona e solta o botão de microfone
    Browser->>API: Multipart com audio=gravacao.webm
    API->>Gemini: Envia bytes e MIME audio/webm
    Gemini-->>API: Texto transcrito
    API-->>Browser: {status: ok, text}
    Browser->>Chat: Envia o texto transcrito
    Chat-->>Browser: Resposta textual e áudio TTS
```

## Decisões e limites atuais

- O banco padrão é SQLite, configurado em `purpleassistant/purpleassistant/settings.py`.
- O arquivo `.env` fornece `GEMINI_API_KEY` por `python-decouple`.
- A API Gemini é usada tanto diretamente pelo SDK `google-genai` quanto pelo endpoint compatível com OpenAI no serviço de chat.
- O ESP32 consulta o backend; não há fila externa ou broker MQTT implementado.
- Os logs de negócio são registros no modelo `SystemLog`, não arquivos em `logs/app.log`.
