
# 🎙️ PurpleAssistant

<p align="center">
  <img src="./screenshots/robo.png" alt="PurpleAssistant + InMoov" width="400px">
</p>

**PurpleAssistant** é um **assistente de voz inteligente baseado na API do ChatGPT**, integrado a dispositivos **IoT com ESP32**, com um **dashboard web desenvolvido em Django** para controle, monitoramento e histórico das interações.

O projeto tem como **objetivo final atuar como o módulo de inteligência por voz do robô humanoide open source InMoov**, sendo responsável pela interpretação de comandos, comunicação com o hardware e respostas inteligentes.

---

## 📋 Visão Geral

O PurpleAssistant permite que usuários interajam com um sistema de inteligência artificial por **voz ou texto**, enviando comandos que são processados pela API do ChatGPT e retornados ao usuário através de um sistema web e dispositivos embarcados.

O sistema foi projetado com foco em:
- Integração entre **IA + IoT + Robótica**
- Arquitetura modular
- Expansão futura para controle físico de atuadores do InMoov

---

## 🎯 Objetivo do Projeto

- Criar um **assistente de voz acessível**
- Integrar **ESP32 + Backend Web**
- Explorar **IA aplicada à robótica**
- Servir como base para um **robô humanoide open source (InMoov)**

---

## ✨ Funcionalidades

- 🎤 Envio de perguntas por texto
- 🧠 Processamento de linguagem natural via ChatGPT API
- 📊 Dashboard web para visualização das interações
- 📚 Histórico completo de comandos e respostas
- 🔌 Comunicação com ESP32 via rede Wi-Fi
- 🔐 Sistema básico de autenticação
- ⚙️ Estrutura preparada para TTS/STT (futuro)

---

## 🖥️ Demonstração do Sistema

### Página Inicial
<img src="./screenshots/landing_page.png" width="800"/>

### Acesso ao Sistema
<img src="./screenshots/login.png" width="800"/>

### Dashboard Web
<img src="./screenshots/dashboard.png" width="800"/>

### Histórico de Interações
<img src="./screenshots/history.png" width="800"/>

---

## 🛠️ Tecnologias Utilizadas

### Backend
| Tecnologia | Descrição |
|----------|-----------|
| **Python** | Linguagem principal |
| **Django** | Backend web e lógica do sistema |
| **Django Rest Framework** | API para comunicação com dispositivos |
| **SQLite** | Banco de dados (desenvolvimento) |
| **Autenticação Django** | Controle de acesso |

### Frontend (Dashboard Web)
| Tecnologia | Descrição |
|----------|-----------|
| **HTML5** | Estrutura das páginas |
| **CSS3** | Estilização |
| **JavaScript** | Interatividade |
| **Templates Django** | Renderização server-side |

### IoT / Hardware
| Tecnologia | Descrição |
|----------|-----------|
| **ESP32** | Microcontrolador principal |
| **Wi-Fi** | Comunicação com o backend |
| **Microfone** | Captura de áudio (planejado) |
| **Alto-falante** | Resposta por voz (planejado) |

### Inteligência Artificial
| Tecnologia | Descrição |
|----------|-----------|
| **ChatGPT API** | Processamento de linguagem natural |
| **TTS / STT** | Conversão texto ↔ áudio (planejado) |

---

## 🏗️ Arquitetura do Sistema

```

┌──────────────────────┐
│  Dashboard Web       │
│ (HTML, CSS, JS)      │
└─────────▲────────────┘
│
│ HTTP
▼
┌──────────────────────┐
│   Backend Django     │
│  - Autenticação      │
│  - Histórico         │
│  - Regras de negócio │
└─────────▲────────────┘
│
│ Wi-Fi / API
▼
┌──────────────────────┐
│        ESP32         │
│  - Recebe comandos   │
│  - Executa ações     │
│  - Retorna status    │
└─────────▲────────────┘
│
▼
┌──────────────────────┐
│    ChatGPT API       │
│ Processamento NLP    │
└──────────────────────┘

```

---

## 📁 Estrutura do Projeto

```

purpleassistant/
├── core/                 # Configurações do Django
├── apps/                 # Apps do sistema
│   ├── users/            # Autenticação
│   ├── dashboard/        # Interface web
│   ├── iot/              # Comunicação com ESP32
│   └── history/          # Histórico de interações
├── templates/            # Templates HTML
├── static/               # CSS e JS
├── screenshots/          # Imagens do sistema
├── db.sqlite3            # Banco de dados
└── manage.py

````

---

## 🤖 Integração com o Robô InMoov

O PurpleAssistant foi concebido para atuar como o **“cérebro conversacional” do InMoov**, sendo responsável por:

- Interpretação de comandos por voz
- Processamento de linguagem natural
- Envio de comandos ao microcontrolador
- Retorno de respostas inteligentes

A integração com motores, servos e sensores do InMoov será feita futuramente através de módulos adicionais conectados ao ESP32/Arduino.

## 📌 Status do Projeto

🚧 Em desenvolvimento
🔜 Integração completa de áudio (STT/TTS)
🔜 Comunicação direta com módulos do InMoov
🔜 Expansão para controle físico de atuadores

---

## 📄 Licença

Este projeto está sob a licença **MIT**. Consulte o arquivo [LICENSE](LICENSE).

---

## 👤 Autores

- **Tayane Emanuely da Silva** – Autora  
  GitHub: https://github.com/SilvaTayane  

- **Fábio Júnior** – Colaborador  
  Acadêmico de Engenharia da Computação – IFMT  
  Técnico em Informática – IFMT  
  GitHub: https://github.com/fabio-jr-sm

---

## 🙏 Referências

* [InMoov Open Source Robot](https://inmoov.fr/)
* [Thingiverse – InMoov Head](https://www.thingiverse.com/thing:6030262)
* [OpenAI – ChatGPT API](https://platform.openai.com/)

