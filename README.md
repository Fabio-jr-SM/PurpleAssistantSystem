<div align="center">

<img src="./screenshots/robo.png" alt="PurpleAssistant + InMoov" width="300px"/>

# 🟣 PurpleAssistant

**Assistente de voz inteligente com IA, IoT e Robótica**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Django](https://img.shields.io/badge/Django-4.x-092E20?style=for-the-badge&logo=django&logoColor=white)](https://djangoproject.com)
[![ESP32](https://img.shields.io/badge/ESP32-IoT-E7352C?style=for-the-badge&logo=espressif&logoColor=white)](https://espressif.com)
[![OpenAI](https://img.shields.io/badge/ChatGPT-API-412991?style=for-the-badge&logo=openai&logoColor=white)](https://platform.openai.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Em%20Desenvolvimento-orange?style=for-the-badge)]()

> 🤖 Módulo de inteligência por voz do robô humanoide open source **[InMoov](https://inmoov.fr/)** — combinando IA, IoT e robótica em uma arquitetura modular e expansível.

</div>

---

## 📌 Índice

- [Sobre o Projeto](#-sobre-o-projeto)
- [Funcionalidades](#-funcionalidades)
- [Demonstração](#-demonstração)
- [Arquitetura](#-arquitetura-do-sistema)
- [Tecnologias](#-tecnologias-utilizadas)
- [Pré-requisitos](#-pré-requisitos)
- [Instalação](#-instalação-e-configuração)
- [Como Usar](#-como-usar)
- [Estrutura do Projeto](#-estrutura-do-projeto)
- [Integração com o InMoov](#-integração-com-o-robô-inmoov)
- [Roadmap](#-roadmap)
- [Contribuindo](#-contribuindo)
- [Autores](#-autores)
- [Licença](#-licença)

---

## 💡 Sobre o Projeto

O **PurpleAssistant** é um assistente de voz inteligente que conecta **Inteligência Artificial**, **dispositivos IoT com ESP32** e um **dashboard web em Django**. O sistema permite que usuários interajam via texto ou voz com um modelo de linguagem natural (ChatGPT), cujas respostas são processadas e distribuídas ao hardware embarcado.

O projeto foi concebido com um objetivo maior: **servir como o "cérebro conversacional" do robô humanoide open source InMoov**, interpretando comandos, comunicando-se com o hardware e fornecendo respostas inteligentes em tempo real.

### 🎯 Objetivos

- ✅ Criar um assistente de voz acessível e modular
- ✅ Integrar ESP32 com um backend web robusto
- ✅ Explorar IA aplicada à robótica open source
- 🔜 Servir de base para controle físico do robô InMoov

---

## ✨ Funcionalidades

| Funcionalidade | Status |
|---|---|
| 🎤 Envio de perguntas por texto | ✅ Disponível |
| 🧠 Processamento via ChatGPT API | ✅ Disponível |
| 📊 Dashboard web de monitoramento | ✅ Disponível |
| 📚 Histórico completo de interações | ✅ Disponível |
| 🔌 Comunicação com ESP32 via Wi-Fi | ✅ Disponível |
| 🔐 Sistema de autenticação | ✅ Disponível |
| 🔊 Text-to-Speech (TTS) | 🔜 Em breve |
| 🎙️ Speech-to-Text (STT) | 🔜 Em breve |
| 🦾 Controle de atuadores do InMoov | 🔜 Em breve |

---

## 🖥️ Demonstração

<details>
<summary><strong>📸 Ver capturas de tela</strong></summary>

### Página Inicial
<img src="./screenshots/landing_page.png" width="800"/>

### Login
<img src="./screenshots/login.png" width="800"/>

### Dashboard Web
<img src="./screenshots/dashboard.png" width="800"/>

### Histórico de Interações
<img src="./screenshots/history.png" width="800"/>

</details>

---

## 🏗️ Arquitetura do Sistema

```
┌─────────────────────┐        ┌─────────────────────┐
│   Dashboard Web     │◄──────►│   Backend Django     │
│  (HTML, CSS, JS)    │  HTTP  │  - Auth & Histórico  │
└─────────────────────┘        │  - Regras de negócio │
                                └──────────┬──────────┘
                                           │
                                    Wi-Fi / REST
                                           │
                                ┌──────────▼──────────┐
                                │       ESP32          │
                                │  - Recebe comandos   │
                                │  - Executa ações     │
                                │  - Retorna status    │
                                └──────────┬──────────┘
                                           │
                                    API Request
                                           │
                                ┌──────────▼──────────┐
                                │    ChatGPT API       │
                                │  Processamento NLP   │
                                └─────────────────────┘
```

---

## 🛠️ Tecnologias Utilizadas

### 🐍 Backend
- **Python 3.10+** — Linguagem principal
- **Django 4.x** — Framework web e lógica do sistema
- **Django REST Framework** — API para comunicação com dispositivos
- **SQLite** — Banco de dados para desenvolvimento

### 🌐 Frontend
- **HTML5 / CSS3 / JavaScript** — Interface do dashboard
- **Django Templates** — Renderização server-side

### 🔧 IoT / Hardware
- **ESP32** — Microcontrolador principal
- **Wi-Fi** — Comunicação com o backend
- **Microfone** — Captura de áudio *(planejado)*
- **Alto-falante** — Resposta por voz *(planejado)*

### 🤖 Inteligência Artificial
- **ChatGPT API (OpenAI)** — Processamento de linguagem natural
- **TTS / STT** — Conversão texto ↔ áudio *(planejado)*

---

## ⚙️ Pré-requisitos

Antes de começar, certifique-se de ter instalado:

- [Python 3.10+](https://python.org/downloads/)
- [Git](https://git-scm.com/)
- Uma chave de API válida da [OpenAI](https://platform.openai.com/api-keys)
- Hardware ESP32 *(opcional para uso do módulo IoT)*

---

## 🚀 Instalação e Configuração

### 1. Clone o repositório

```bash
git clone https://github.com/SilvaTayane/purpleassistant.git
cd purpleassistant
```

### 2. Crie e ative um ambiente virtual

```bash
# Linux / macOS
python -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure as variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto:

```env
SECRET_KEY=sua_secret_key_django
DEBUG=True
OPENAI_API_KEY=sua_chave_openai_aqui
ALLOWED_HOSTS=localhost,127.0.0.1
```

### 5. Aplique as migrações do banco de dados

```bash
python manage.py migrate
```

### 6. Crie um superusuário (opcional)

```bash
python manage.py createsuperuser
```

### 7. Inicie o servidor de desenvolvimento

```bash
python manage.py runserver
```

Acesse o sistema em: **[http://localhost:8000](http://localhost:8000)**

---

## 📖 Como Usar

1. **Acesse o dashboard** em `http://localhost:8000`
2. **Faça login** com suas credenciais
3. **Digite ou fale** um comando no campo de entrada
4. O sistema processa a entrada via **ChatGPT API**
5. A resposta é exibida no dashboard e enviada ao **ESP32** (se conectado)
6. O **histórico** de todas as interações fica salvo na aba de histórico

---

## 📁 Estrutura do Projeto

```
purpleassistant/
│
├── core/                   # Configurações globais do Django
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── apps/
│   ├── users/              # Autenticação e gerenciamento de usuários
│   ├── dashboard/          # Interface web principal
│   ├── iot/                # Comunicação com ESP32
│   └── history/            # Histórico de interações
│
├── templates/              # Templates HTML globais
├── static/                 # Arquivos estáticos (CSS, JS, imagens)
├── screenshots/            # Capturas de tela do sistema
│
├── .env.example            # Exemplo de variáveis de ambiente
├── requirements.txt        # Dependências do projeto
├── manage.py               # CLI do Django
└── db.sqlite3              # Banco de dados SQLite
```

---

## 🦾 Integração com o Robô InMoov

O PurpleAssistant foi projetado para ser o módulo de inteligência conversacional do [InMoov](https://inmoov.fr/), o primeiro robô humanoide open source do mundo.

**Responsabilidades do módulo:**

- 🎤 Interpretação de comandos por voz
- 🧠 Processamento de linguagem natural via ChatGPT
- 📡 Envio de comandos ao microcontrolador (ESP32/Arduino)
- 🔊 Retorno de respostas inteligentes em áudio

> A integração com servos, motores e sensores do InMoov será expandida futuramente através de módulos adicionais conectados ao ESP32/Arduino Mega.

**Referências do hardware:**
- [InMoov – Site Oficial](https://inmoov.fr/)
- [InMoov Head – Thingiverse](https://www.thingiverse.com/thing:6030262)

---

## 🗺️ Roadmap

- [x] Dashboard web funcional
- [x] Integração com ChatGPT API
- [x] Comunicação com ESP32 via Wi-Fi
- [x] Sistema de autenticação
- [x] Histórico de interações
- [ ] Integração de Text-to-Speech (TTS)
- [ ] Integração de Speech-to-Text (STT)
- [ ] Comunicação direta com módulos do InMoov
- [ ] Controle físico de atuadores (servos/motores)
- [ ] Suporte a múltiplos idiomas
- [ ] Deploy em produção

---

## 🤝 Contribuindo

Contribuições são bem-vindas! Para contribuir:

1. Faça um **fork** do repositório
2. Crie uma branch para sua feature: `git checkout -b feature/minha-feature`
3. Commit suas mudanças: `git commit -m 'feat: adiciona minha feature'`
4. Push para a branch: `git push origin feature/minha-feature`
5. Abra um **Pull Request**

Por favor, siga as boas práticas de commits e documente suas alterações.

---

## 👥 Autores

<table>
  <tr>
    <td align="center">
      <a href="https://github.com/SilvaTayane">
        <img src="https://github.com/SilvaTayane.png" width="80px" alt="Tayane Silva"/><br/>
        <sub><b>Tayane Emanuely</b></sub>
      </a><br/>
      <sub>Autora & Desenvolvedora</sub>
    </td>
    <td align="center">
      <a href="https://github.com/fabio-jr-sm">
        <img src="https://github.com/fabio-jr-sm.png" width="80px" alt="Fábio Júnior"/><br/>
        <sub><b>Fábio Júnior</b></sub>
      </a><br/>
      <sub>Colaborador</sub>
    </td>
  </tr>
</table>

---

## 📄 Licença

Este projeto está licenciado sob a **Licença MIT**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

---

<div align="center">

Feito com 💜 por [Tayane Silva](https://github.com/SilvaTayane) & [Fábio Júnior](https://github.com/fabio-jr-sm)

⭐ Se este projeto foi útil para você, considere deixar uma estrela no repositório!

</div>
