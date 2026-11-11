# PurpleAssistant

> A sincronização labial do Gemini Live está documentada em [`docs/sincronizacao-labial.md`](docs/sincronizacao-labial.md). O áudio permanece no computador; o ESP32 recebe apenas intensidade para o servo.

Assistente conversacional web integrado a IA generativa, áudio, ESP32 e robótica. O sistema oferece uma interface Django para autenticação, conversas por texto e voz, histórico, dashboard de uso, logs operacionais e entrega de áudio ao dispositivo.

> Estado atual: projeto em desenvolvimento. A integração de atuadores do robô ainda não faz parte do fluxo implementado.

## O que já está implementado

- Conversas por texto na tela **Talk**.
- Captura de áudio no navegador e envio para transcrição.
- Transcrição local de áudio com Faster-Whisper, sem enviar o áudio ao Gemini.
- Geração de resposta textual usando o endpoint compatível com OpenAI da API Gemini.
- Síntese de voz (TTS) com Gemini e armazenamento em `media/`.
- Histórico de interações por usuário, com agrupamento por data na tela Talk.
- Dashboard com estatísticas de interações, áudio, sucesso/erro e logs.
- Comunicação HTTP com ESP32 para disponibilizar o áudio gerado.
- Atualização e consulta do status de rede do ESP32.
- Entrega de saudações e respostas TTS ao ESP32 por fila de áudios pendentes.
- Registro de logs em banco por meio do modelo `SystemLog`.
- Live Interaction integrado Ã  tela **Conversar**, sem nova aba ou histÃ³rico separado.
- Conversa por voz bidirecional com `gemini-3.8-live` via WebSocket.
- TranscriÃ§Ã£o incremental da fala do usuÃ¡rio e da resposta do Purple.
- PersistÃªncia dos turnos Live no mesmo modelo `InteractionHistory` do chat textual.
- Administração de usuários e perfis com papéis `admin` e `user`.
- Saudação de login personalizada com o nome do usuário e reprodução automática no dashboard.

## Visão rápida da arquitetura

```mermaid
flowchart LR
    U[Usuário] --> WEB[Templates Django + JavaScript]
    WEB --> DJ[Django]
    DJ --> DB[(SQLite)]
    DJ --> GEM[Google Gemini]
    WEB -. WebSocket + token efÃªmero .-> GEM
    DJ --> ESP[ESP32 via HTTP]
    DJ --> MEDIA[(media/)]
    ESP --> DJ
```

Para a arquitetura detalhada, consulte [`docs/arquitetura.md`](docs/arquitetura.md). Para o fluxo de cada usuário, consulte [`docs/guia-do-usuario.md`](docs/guia-do-usuario.md).

## Live Interaction na tela Conversar

O Live Interaction Ã© uma segunda modalidade da mesma conversa. O botÃ£o de microfone fica integrado ao campo de mensagem; ao ativÃ¡-lo, o campo textual Ã© substituÃ­do temporariamente pelos controles de voz, enquanto o histÃ³rico continua visÃ­vel.

```mermaid
sequenceDiagram
    actor Usuario
    participant Browser as talk.js
    participant Django as /assistantapi/live/token/
    participant Gemini as Gemini Live
    participant Historico as /assistantapi/live/interaction/

    Usuario->>Browser: Clica no microfone
    Browser->>Browser: Solicita permissao do microfone
    Browser->>Django: Solicita token efemero autenticado
    Django-->>Browser: Token de uso unico
    Browser->>Gemini: Abre WebSocket com gemini-3.8-live
    Gemini-->>Browser: setupComplete
    loop Sessao ativa
        Browser->>Gemini: PCM mono 16 kHz em blocos curtos
        Gemini-->>Browser: Transcricao parcial/final e PCM 24 kHz
        Browser->>Browser: Atualiza bolhas e reproduz audio
    end
    Browser->>Historico: Persiste pergunta e resposta finalizadas
    Usuario->>Browser: Encerra e retorna ao texto
```

```mermaid
stateDiagram-v2
    [*] --> Inativo
    Inativo --> Conectando: clicar no microfone
    Conectando --> Ouvindo: setupComplete
    Conectando --> Erro: permissao ou conexao falha
    Ouvindo --> Transcrevendo: transcricao parcial
    Transcrevendo --> Processando: fala finalizada
    Processando --> Falando: resposta recebida
    Falando --> Ouvindo: turnComplete
    Ouvindo --> Encerrado: encerrar
    Falando --> Encerrado: interromper
    Erro --> Inativo: tentar novamente
    Encerrado --> Inativo: retornar ao texto
```

O navegador conecta diretamente ao Live API depois de receber um token efÃªmero do Django. Isso evita encaminhar cada pacote de Ã¡udio pelo backend e reduz a latÃªncia. A chave permanente `GEMINI_API_KEY` nunca Ã© enviada ao navegador.

Rotas adicionais do Live Interaction:

| Rota | Uso |
|---|---|
| `/assistantapi/live/token/` | Emite token efemero restrito ao Gemini Live |
| `/assistantapi/live/interaction/` | Persiste um turno Live no historico unificado |
| `/assistantapi/live/event/` | Registra eventos sanitizados de conexão e áudio nos relatórios |

## Requisitos

- Python 3.10 ou superior.
- Git.
- Uma chave `GEMINI_API_KEY`.
- Docker e Docker Compose, opcionalmente.
- ESP32, opcionalmente, para o fluxo de entrega de áudio.

As versões atualmente fixadas estão em [`purpleassistant/requirements.txt`](purpleassistant/requirements.txt).

## Instalação local

No Windows PowerShell:

```powershell
cd purpleassistant
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Crie `purpleassistant/.env`:

```env
GEMINI_API_KEY=sua_chave_gemini
WHISPER_MODEL=small
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
WHISPER_CPU_THREADS=4
WHISPER_BEAM_SIZE=5
```

Aplique as migrações e crie um administrador:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/` e entre por `http://127.0.0.1:8000/login/`.

## Execução com Docker

```powershell
cd purpleassistant
docker compose up --build
```

O serviço ficará disponível em `http://127.0.0.1:8000/`. O arquivo [`docker-compose.yml`](purpleassistant/docker-compose.yml) carrega as variáveis do arquivo `.env` e persiste `media/` e `staticfiles/` em volumes Docker.

## Principais rotas

| Rota | Uso |
|---|---|
| `/` | Página inicial |
| `/login/` | Login e logout |
| `/dashboard/` | Métricas e visão geral |
| `/talk/` | Conversas e envio de texto/áudio |
| `/history/` | Histórico detalhado |
| `/networkconfig/` | Configuração e status da rede |
| `/reportscontent/` | Logs do sistema para administradores |
| `/assistantapi/ask/` | Processa pergunta e gera áudio |
| `/assistantapi/transcribe/` | Transcreve arquivo de áudio |
| `/assistantapi/generate/` | Gera TTS a partir de texto |
| `/assistantapi/esp32/latest-audio/` | ESP32 busca áudio pendente |

Os contratos HTTP completos estão em [`docs/api.md`](docs/api.md).

## Estrutura do repositório

```text
PurpleAssistantSystem/
├── docs/                         # Documentação técnica e de usuário
├── screenshots/                  # Imagens do sistema
├── arduino code/                 # Sketches e testes do ESP32/Arduino
└── purpleassistant/
    ├── apps/
    │   ├── assistantapi/         # API, Gemini, TTS, transcrição e ESP32
    │   ├── dashboard/            # Dashboard e fluxo legado de chat
    │   ├── history/              # Histórico de interações
    │   ├── networkconfig/        # Status de rede e dispositivo
    │   ├── reportscontent/       # Logs e relatórios
    │   ├── talk/                 # Tela principal de conversas
    │   └── users/                # Login, perfis e administração
    ├── core/                     # Página inicial do projeto
    ├── purpleassistant/          # Configurações, URLs, ASGI e WSGI
    ├── templates/                # HTML server-side
    ├── static/                   # CSS, JavaScript e imagens
    ├── media/                    # Áudios gerados e enviados
    ├── manage.py
    ├── requirements.txt
    └── docker-compose.yml
```

## Documentação

- [`docs/README.md`](docs/README.md) — índice da documentação.
- [`docs/arquitetura.md`](docs/arquitetura.md) — componentes, camadas e fluxos Mermaid.
- [`docs/modelo-de-dados.md`](docs/modelo-de-dados.md) — entidades e diagrama de classes.
- [`docs/api.md`](docs/api.md) — rotas, payloads e respostas.
- [`docs/guia-do-usuario.md`](docs/guia-do-usuario.md) — uso do sistema por perfil.
- [`docs/desenvolvimento.md`](docs/desenvolvimento.md) — ambiente, testes e manutenção.
- [`docs/configuracao.md`](docs/configuracao.md) — variáveis, segurança e infraestrutura.
- [`docs/hardware-esp32.md`](docs/hardware-esp32.md) — integração com ESP32.

## Segurança e configuração

As configurações atuais estão em [`purpleassistant/purpleassistant/settings.py`](purpleassistant/purpleassistant/settings.py). Antes de publicar o sistema:

- mova `SECRET_KEY` para variável de ambiente;
- defina `DEBUG=False`;
- substitua `ALLOWED_HOSTS=['*']` por hosts explícitos;
- restrinja `CORS_ALLOW_ALL_ORIGINS`;
- não versione arquivos `.env`, banco local ou áudio privado;
- use HTTPS e autenticação adequada para dispositivos em produção.

## Licença e contribuição

Consulte a licença presente no repositório antes de distribuir o projeto. Para contribuir, crie uma branch, documente a alteração, execute as verificações disponíveis e abra um pull request.
