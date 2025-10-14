# PurpleAssistant

**Assistente de voz inteligente baseado em ChatGPT**

O **PurpleAssistant** é um sistema modular de inteligência artificial projetado para oferecer **interação por voz natural** com o usuário, permitindo desde respostas conversacionais até controle de dispositivos IoT e execução de tarefas personalizadas.

Inspirado em assistentes como Alexa e Google Assistant, o PurpleAssistant tem como diferencial a **integração aberta e personalizável**, permitindo que desenvolvedores e educadores o utilizem em projetos de robótica, automação residencial e ensino de IA.

---

## Visão Geral da Arquitetura

O projeto é dividido em **módulos independentes**, organizados em **apps** e um **core** central responsável pela orquestração dos serviços:

```
PurpleAssistant/
├── core/                    # Núcleo do sistema: lógica principal, autenticação, logs e APIs
├── apps/
│   ├── voice/               # Reconhecimento e síntese de voz (STT/TTS)
│   ├── chat/                # Processamento de linguagem natural e integração com ChatGPT
│   ├── iot/                 # Controle e monitoramento de dispositivos IoT
│   ├── user/                # Gerenciamento de usuários e perfis
│   ├── settings/            # Configurações do assistente (voz, idioma, modos)
│   └── skills/              # Extensões personalizadas (módulos adicionais)
├── frontend/                # Interface web/app (React)
├── backend/                 # API REST (Django ou FastAPI)
├── docs/                    # Documentação técnica e guias
└── README.md
```

---

## Tecnologias Principais

* **Backend:** Django REST Framework / FastAPI
* **Frontend:** Bootstrap + TailwindCSS
* **IA:** API OpenAI (GPT)
* **Voz:** Whisper (Speech-to-Text) + TTS (gTTS / ElevenLabs / Coqui)
* **Banco de Dados:** PostgreSQL / SQLite (modo local)
* **IoT:** MQTT / ESP32 / Raspberry Pi
* **Autenticação:** JWT + OAuth2
* **Infraestrutura:** Docker / Nginx / Gunicorn

---

## Principais Recursos

* **Conversas naturais por voz**
* **Arquitetura modular baseada em “skills”**
* **Integração com dispositivos IoT (ESP32, sensores, relés)**
* **Interface web intuitiva com painel de controle**
* **Resposta em áudio com vozes naturais**
* **Perfis de usuários e personalização de comportamento**
* **Modo de aprendizado contínuo e histórico de interações**

---

## Extensibilidade

Cada módulo (“skill”) pode ser adicionado de forma independente, permitindo que o assistente aprenda novas funções — como previsão do tempo, agenda pessoal, controle de robôs, ou respostas sobre temas específicos.

---

## Objetivo

O PurpleAssistant foi criado para ser **educacional e extensível**, servindo como base para projetos de:

* Ensino de **Inteligência Artificial e Robótica**
* **Assistentes personalizados** em laboratórios, escolas ou residências
* **Interfaces acessíveis** para pessoas com deficiência visual