# Documentação do PurpleAssistant

## Comece por aqui

1. [Visão geral e instalação](../README.md)
2. [Arquitetura](arquitetura.md)
3. [Modelo de dados e diagrama de classes](modelo-de-dados.md)
4. [API e rotas](api.md)
5. [Guia do usuário](guia-do-usuario.md)
6. [Desenvolvimento e manutenção](desenvolvimento.md)
7. [Configuração e segurança](configuracao.md)
8. [Integração com ESP32](hardware-esp32.md)

Material complementar: [Power BI](powerbi.md).

## SincronizaÃ§Ã£o labial

Consulte [`sincronizacao-labial.md`](sincronizacao-labial.md) para a arquitetura WebSocket, configuraÃ§Ã£o do token do ESP32, firmware do servo e roteiro de testes fÃ­sicos.

## Escopo atual

O recurso de voz em tempo real estÃ¡ documentado principalmente em `arquitetura.md`, `api.md` e `guia-do-usuario.md`. O Live Interaction permanece dentro da tela Conversar e compartilha o histÃ³rico com o modo texto.

O PurpleAssistant é uma aplicação Django monolítica modular. O navegador conversa com as views e APIs Django; o backend consulta o Gemini, salva histórico/logs, gera arquivos de áudio e disponibiliza esses arquivos ao ESP32.

Os documentos foram escritos a partir do código atual. Rotas ou recursos descritos como futuros não devem ser considerados implementados.
