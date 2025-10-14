# 🏗️ Arquitetura de Software – PurpleAssistant

**Assistente de voz inteligente com integração IA + IoT + Backend Django + Frontend React**

---

## 💜 1. Visão Geral

O **PurpleAssistant** é um sistema modular que integra **IA conversacional**, **reconhecimento e síntese de voz**, **interface web**, e **controle de dispositivos IoT (ESP32)**.  
Foi projetado para ser **acessível, responsivo e extensível**, com uma arquitetura baseada em **camadas independentes**.

---

## 🧩 2. Arquitetura em Camadas

### 🖥️ Camada 1 – Interface (Front-end e Voz)
**Função:** Interação com o usuário por texto ou voz.  
**Tecnologias:**  
- React (dashboard web)  
- Tailwind CSS (UI)  
- Web Speech API / Whisper (reconhecimento de voz)  
- TTS (text-to-speech)  

**Responsabilidades:**
- Capturar comandos de voz/texto  
- Exibir respostas e logs  
- Reproduzir respostas em áudio  
- Mostrar status de dispositivos IoT  

---

### ⚙️ Camada 2 – Aplicação (Backend Django + API)
**Framework:** Django + Django Rest Framework  
**Função:** Lógica de aplicação e integração com serviços externos.  
**Responsabilidades:**
- Processar comandos de texto/voz  
- Consultar o modelo de IA (ChatGPT)  
- Enviar e receber dados IoT  
- Gerenciar usuários, dispositivos e permissões  

---

### 🧠 Camada 3 – Núcleo (Core)
📦 Diretório: `core/`

O **coração do sistema**, que centraliza toda a lógica reutilizável e os serviços de IA, IoT e segurança.

```

core/
├── ai/
│   ├── chatgpt_service.py     # Comunicação com API da OpenAI
│   ├── tts_service.py         # Conversão de texto em fala
│   ├── stt_service.py         # Conversão de voz em texto
│   ├── nlp_utils.py           # Processamento de linguagem natural
│   └── emotion_detection.py   # (opcional) análise emocional
│
├── iot/
│   ├── mqtt_client.py         # Comunicação via MQTT
│   ├── device_manager.py      # Cadastro e controle de dispositivos
│   ├── esp32_interface.py     # Integração com hardware ESP32
│   └── actions.py             # Comandos IoT (ex: ligar/desligar)
│
├── utils/
│   ├── logger.py              # Sistema de logs centralizado
│   ├── config_loader.py       # Carregamento de configurações
│   ├── formatters.py          # Funções auxiliares
│   └── security.py            # Criptografia e autenticação
│
├── base/
│   ├── models.py              # Modelos abstratos base
│   ├── mixins.py              # Comportamentos reutilizáveis
│   └── permissions.py         # Controle de acesso granular
└── **init**.py

```

---

### 🧱 Camada 4 – Aplicativos Django (Apps)

Diretório: `/apps/`

Cada **app** é responsável por um domínio funcional do sistema.

```

apps/
├── users/             # Autenticação, perfis e permissões
├── voice/             # Processamento e histórico de voz
├── devices/           # Monitoramento e controle IoT
├── conversations/     # Histórico de conversas com a IA
├── analytics/         # Métricas e relatórios
├── settings/          # Preferências e personalização
└── integrations/      # Integrações com APIs externas (ChatGPT, etc)

```

---

### 🗄️ Camada 5 – Persistência (Banco de Dados)

- **Banco principal:** PostgreSQL  
- **Cache / Mensageria:** Redis  
- **Armazenamento de mídia:** AWS S3 ou GCP Storage  

**Tabelas principais:**
- `User`
- `Conversation`
- `VoiceCommand`
- `Device`
- `DeviceAction`
- `AssistantSettings`

---

### 🧰 Camada 6 – Infraestrutura

- **Docker** → Empacotamento e deploy  
- **Nginx + Gunicorn** → Servidor de produção  
- **Celery + Redis** → Processamento assíncrono (ex: conversão de áudio)  
- **MQTT Broker** (Mosquitto) → Comunicação com ESP32  
- **HTTPS + JWT + 2FA** → Segurança e autenticação  

---

## 🔐 3. Segurança

- Autenticação JWT (com refresh tokens)  
- Two-Factor Authentication (2FA)  
- Criptografia de dados sensíveis  
- Logs e auditoria de comandos de voz  
- Permissões baseadas em papéis  
- Limite de requisições por IP e por usuário  

---

## 🔊 4. Fluxo de Comunicação (Exemplo)

**Usuário:** “Purple, ligue a luz da sala.”

1. 🎤 A interface captura o áudio (navegador ou ESP32).  
2. 🧠 O STT converte fala → texto.  
3. 🌐 O texto é enviado via API `/api/voice/process/`.  
4. ⚙️ O backend processa a intenção, envia via MQTT ao ESP32.  
5. 💡 O ESP32 executa o comando (ligar luz).  
6. 🔁 O backend registra o evento no banco.  
7. 🗣️ O TTS converte a resposta “Luz ligada” em fala e reproduz.  

---

## 📁 5. Estrutura de Pastas (Resumo)

```

purpleassistant/
│
├── core/                 # Núcleo de IA, IoT e serviços genéricos
├── apps/
│   ├── users/
│   ├── voice/
│   ├── devices/
│   ├── conversations/
│   ├── analytics/
│   └── integrations/
│
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── dev.py
│   │   ├── prod.py
│   │   └── ai.py
│   ├── urls.py
│   └── wsgi.py
│
├── static/
├── media/
├── templates/
├── scripts/
│   ├── setup.sh
│   ├── run_dev.sh
│   └── update_models.sh
│
├── tests/
└── manage.py

```

---

## 🌍 6. Tecnologias Principais

| Camada | Tecnologias |
|--------|--------------|
| Frontend | React, TailwindCSS, Web Speech API |
| Backend | Django + Django Rest Framework |
| IA | OpenAI API (ChatGPT), Whisper, TTS |
| Banco | PostgreSQL |
| IoT | MQTT, ESP32 |
| Infra | Docker, Redis, Nginx, Celery |
| Segurança | JWT, 2FA, HTTPS |
| Logs | Loguru / Django Logging |

---

## 🚀 7. Possíveis Extensões

- Suporte a **voz personalizada**
- **Idiomas múltiplos**
- Integração com **ChatGPT Voice / Realtime API**
- Painel “modo desenvolvedor” com criação de fluxos customizados
- Conexão com **assistente local (Raspberry Pi)**

---

## 🔄 Diagrama de Alto Nível

```

┌────────────────────┐
│     Frontend       │
│ (React + Web Audio)│
└─────────┬──────────┘
│ REST / WebSocket
┌─────────▼──────────┐
│     Backend         │
│ (Django + DRF)      │
└─────────┬──────────┘
│ MQTT / API
┌─────────▼──────────┐
│   Core (IA + IoT)   │
│ ChatGPT / ESP32     │
└─────────┬──────────┘
│
┌─────────▼──────────┐
│   Banco + Cache     │
│ PostgreSQL / Redis  │
└────────────────────┘

```

---

## 🧑‍💻 8. Resumo

O **PurpleAssistant** segue uma arquitetura **modular, escalável e segura**, baseada em boas práticas do ecossistema Django.  
A separação entre **Core**, **Apps** e **Infraestrutura** permite fácil manutenção, expansão e integração com novas tecnologias de IA e IoT.
