# PurpleAssistantSystem  
Sistema assistente inteligente integrado com ESP32, ChatGPT e geração de áudio TTS.

## 📂 Estrutura do Projeto

```

purpleassistant/
│
├── apps/
│   ├── assistantapi/      # API para chat, TTS e comunicação com o ESP32
│   ├── dashboard/         # Interface web para interação com o assistente
│   ├── history/           # Armazenamento e exibição de histórico de conversas
│   ├── networkconfig/     # Configuração de WiFi / rede para dispositivos
│   └── users/             # Sistema de autenticação e usuários
│
├── core/                  # Configurações principais do Django
│   ├── settings.py
│   ├── urls.py
│   ├── logging.py         # Configurações de logs (se aplicável)
│   └── wsgi.py / asgi.py
│
├── media/                 # Onde os arquivos de áudio TTS são armazenados
│
├── static/                # Arquivos estáticos do Django
│
├── templates/             # Templates HTML globais
│
├── manage.py
└── README.md

```

---

# 🧩 Arquitetura do Sistema

O sistema é dividido em **três camadas principais**:

---

## 1. **Camada de Apresentação (Frontend / Dashboard)**  
Localizada em:

```

apps/dashboard/

```

Responsável por:

- Interface web para perguntar ao assistente
- Exibição do histórico
- Reproduzir o áudio no navegador
- Enviar comandos diretamente ao assistente
- Fornecer visualização do status do ESP32

---

## 2. **Camada de API / Lógica de Negócio**

Localizada em:

```

apps/assistantapi/

```

É o "cérebro" da aplicação:

### Endpoints principais:

| Endpoint | Função |
|---------|--------|
| **POST /assistantapi/ask/** | Envia texto → ChatGPT → gera áudio TTS → salva → retorna |
| **POST /assistantapi/generate/** | Gera áudio TTS diretamente (sem chat) |
| **GET /assistantapi/esp32/latest-audio/** | ESP32 baixa o último áudio disponível |
| **POST /assistantapi/esp32/register/** | ESP32 envia informações/status |
| **POST /assistantapi/log/** | Registro de logs de dispositivos |

### Responsabilidades:

- Comunicação com OpenAI
- Geração de áudio TTS
- Salvamento de arquivos
- Logs de erros e auditoria
- Comunicação com dispositivos físicos (ESP32)

Organização recomendada:

```

apps/assistantapi/
│── views.py
│── urls.py
│── services/
│     ├── chat_service.py
│     ├── tts_service.py
│     ├── esp32_service.py
│     └── log_service.py

```

---

## 3. **Camada de Configuração e Infraestrutura (Core)**

Localizada em:

```

core/

```

Responsável por:

- Configurações do Django
- Banco de dados
- ROTAS globais
- Configuração de LOG
- Configuração do CORS
- Parâmetros de API KEY da OpenAI
- Pasta `media/` e upload handlers

---

# 🔊 Fluxo do Assistente (Dashboard → Chat → TTS → ESP32)

```

[Usuário digita pergunta no Dashboard]
↓
/assistantapi/ask/
↓
ChatGPT gera resposta
↓
OpenAI TTS converte resposta em áudio
↓
Arquivo salvo em /media/
↓
Registro de logs no banco e arquivos
↓
ESP32 consulta: /esp32/latest-audio
↓
ESP32 baixa e reproduz via I2S/MAX98357

```

---

# 📡 Comunicação com ESP32

O ESP32 faz chamadas periódicas:

### Buscar o último áudio:
```

GET /assistantapi/esp32/latest-audio/

```

### Enviar estado:
```

POST /assistantapi/esp32/register/
{
"status": "online",
"ip": "192.168.0.50",
"battery": 85
}

```

### Registro de logs:
```

POST /assistantapi/log/

```

---

# 🗃 Banco de Dados

Modelos recomendados:

### **AudioLog**
- filename
- text
- created_at
- delivered_to_esp32 (bool)

### **ChatHistory**
- user
- question
- answer
- audio_file
- timestamp

### **DeviceStatus**
- device_id
- ip
- battery
- last_heartbeat

---

# 📝 Convenções

### ✔️ Onde ficam serviços?  
`apps/assistantapi/services/`

### ✔️ Onde ficam logs?  
`/logs/app.log` (configurado via `core/logging.py`)

### ✔️ Onde salva áudio?  
`/media/tts_xxxxx.wav`

### ✔️ Qual app conversa com ESP32?  
`assistantapi`

### ✔️ Onde fica o front para enviar perguntas?  
`dashboard/views.py`

---

# 🚀 Execução

```

python manage.py runserver

```

---

# 🛠 Dependências Essenciais

```

Django
djangorestframework
requests
openai>=1.0
uuid

```

---

# 📌 Manutenção e Extensão

- Adicionar controle de fila de áudios
- Permitir TTS via voz customizada
- Sistema de usuários e permissões
- Logs avançados para dispositivos físicos
- Suporte a WebSockets para comunicação realtime

---

# 📞 Suporte / Desenvolvimento

Autor: **Fábio Júnior**  
Projeto: Assistente inteligente integrado com ESP32, Django e ChatGPT.

