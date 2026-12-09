# Sprint 3 — Status da implementação

**Data da auditoria:** 08/12/2026  
**Escopo:** repositório inteiro, com foco no fluxo ESP32 ↔ backend ↔ Gemini/áudio.  
**Critério:** “Pronto” significa que existe implementação identificável; “Parcial” significa que há código/documentação, mas falta integração, validação física ou cobertura de uma parte do requisito.

## Resumo

- **Pronto no código:** protocolo WebSocket, captura/transmissão PCM, buffers básicos, VAD básico, streaming de playback e configurações I²S.
- **Parcial:** arquitetura geral, comandos do dispositivo, controle/estados da conversa, personalização, histórico e integração física.
- **Não pronto:** fluxo de áudio do ESP32 conectado diretamente ao Gemini Live e memória/contexto conversacional persistente.
- O **Gemini Live existente é do navegador**: o Django emite um token efêmero e o navegador abre o WebSocket diretamente com o Gemini. O ESP32 segue outro fluxo: STT local → chat Gemini Flash compatível com OpenAI → TTS → WebSocket.

## Checklist da Sprint 3

| Item | Status | Evidência e pendência |
|---|---|---|
| Arquitetura ESP32, backend e Gemini Live | **Parcial** | Há arquitetura documentada e dois fluxos implementados, mas o ESP32 não participa do Gemini Live. Ver `docs/arquitetura.md`, `apps/assistantapi/services/chat_service.py` e `apps/assistantapi/services/esp32_realtime_service.py`. |
| Protocolo bidirecional de áudio | **Pronto** | Protocolo documentado em `docs/esp32-websocket.md`: JSON para controle e frames binários PCM; entrada 16 kHz e saída 24 kHz. |
| INMP441 no ESP32 via I²S | **Implementado, não validado fisicamente** | `arduino code/esp32_c3_realtime/esp32_c3_realtime.ino` configura I²S, GPIO 4/5/6 e leitura em 32 bits. `MIC_SHIFT` ainda precisa ser calibrado no módulo real. |
| Leitura contínua e processamento do áudio | **Pronto no firmware** | `captureAudio()` é chamado continuamente no `loop()`, converte amostras para PCM16 e calcula energia. Falta teste no hardware. |
| Envio contínuo do áudio capturado | **Pronto no código** | O firmware envia chunks binários enquanto está em `Capturing`; o backend acumula os chunks no consumidor WebSocket. |
| Recebimento de dados e comandos pelo ESP32 | **Parcial** | Recebe `registered`, `ready`, `processing`, `playback_start/end` e frames PCM. O firmware ainda não trata explicitamente comandos `audio`, `audio_stop`, `volume` e `mouth` enviados pelo backend. |
| Buffers e controle de fluxo | **Pronto básico** | Há buffer circular de playback no firmware, `bytearray` de captura no backend, limites de chunk/captura e estados de ocupação. Não há backpressure/retentativa robusta validada em rede real. |
| Detecção de início/fim da fala (VAD) | **Parcial** | VAD por limiar de energia (`VAD_THRESHOLD`), silêncio de 700 ms e limite de 10 s. É uma detecção básica, sem calibração, ruído adaptativo ou teste com fala real. |
| Fluxo do ESP32 integrado ao Gemini Live | **Não pronto** | O ESP32 usa `transcribe_audio()` + `ask_chatgpt()` + `generate_audio()`. O Gemini Live está implementado em `static/js/talk.js` para o microfone/alto-falante do navegador. |
| MAX98357A via I²S | **Implementado, não validado fisicamente** | Configuração I²S de saída em GPIO 7/8/9 e 24 kHz no firmware; ligação está descrita em `docs/esp32-websocket.md`. |
| Reprodução contínua das respostas da IA | **Pronto no código** | Backend valida WAV PCM mono 16-bit/24 kHz e transmite frames; firmware enfileira e escreve no I²S. Falta validar áudio no amplificador/alto-falante. |
| Início, interrupção e encerramento pelo dispositivo | **Parcial** | Início/fim automáticos por VAD e timeout estão implementados. Não há comando físico/documentado para interromper a reprodução; o firmware também não trata `audio_stop`. |
| Sincronização escuta/processamento/reprodução | **Parcial** | Existe máquina de estados `Disconnected/Idle/Capturing/Processing/Playing/Error` e estados equivalentes no backend. Faltam recuperação completa de erro e teste ponta a ponta. |
| Personalização pelo perfil do usuário | **Parcial** | `_personalization_instructions()` usa preferências do perfil no chat web. A captura do ESP32 chama `ask_chatgpt(question)` sem usuário, então esse fluxo não recebe o perfil. |
| Adaptação ao contexto da conversa | **Não pronto** | A chamada de chat envia apenas a pergunta atual e instruções fixas; não envia mensagens anteriores nem um identificador de sessão contextual. |
| Histórico de interações no contexto da IA | **Parcial** | Turnos Live do navegador são salvos em `InteractionHistory`; capturas do ESP32 também são salvas, porém sem usuário associado e sem serem reutilizadas como contexto do modelo. |
| Gerenciamento de contexto/memória conversacional | **Não pronto** | Há persistência de histórico para consulta, mas não há memória recuperada/resumida/injetada nas novas chamadas de IA. |
| Integração física microfone/ESP32/amplificador/alto-falante | **Parcial / não validada** | Pinagem, firmware e guia de ligação existem. Não há evidência no repositório de montagem, gravação, teste de áudio ou teste de rede no robô físico. |

## Arquivos principais encontrados

- Firmware em `arduino code/esp32_c3_realtime/esp32_c3_realtime.ino`.
- Exemplo de credenciais do dispositivo em `arduino code/esp32_c3_realtime/secrets.example.h`.
- Protocolo e pinagem em `docs/esp32-websocket.md`.
- Consumidor WebSocket em `purpleassistant/apps/assistantapi/consumers.py`.
- Pipeline ESP32 STT → chat → TTS em `purpleassistant/apps/assistantapi/services/esp32_realtime_service.py`.
- Gemini Live do navegador em `purpleassistant/apps/assistantapi/services/chat_service.py` e `purpleassistant/static/js/talk.js`.
- Preferências do perfil em `purpleassistant/apps/users/models.py` e histórico em `purpleassistant/apps/history/models.py`.

## Validação executada

- `python manage.py check`: **passou**, sem problemas do sistema Django.
- `python manage.py test -v 2`: terminou com **0 testes encontrados**. Existem testes escritos em `apps/assistantapi/tests.py`, mas o layout atual não os inclui na descoberta padrão; portanto não considero os fluxos automaticamente validados.
- Não foi possível considerar a integração física validada sem evidência de compilação/gravação e execução no ESP32, INMP441 e MAX98357A.

## Próximas pendências para fechar a Sprint 3

1. Escolher e implementar uma única integração de voz do ESP32 com o Gemini Live, ou formalizar que o ESP32 ficará no pipeline STT/TTS tradicional.
2. Implementar no firmware os comandos `audio`, `audio_stop`, `volume` e `mouth`, ou removê-los do protocolo se não forem necessários.
3. Associar a sessão do ESP32 ao usuário e injetar perfil + histórico/resumo no prompt.
4. Criar memória/contexto conversacional real entre turnos.
5. Corrigir a descoberta dos testes e executar os testes WebSocket/Live.
6. Compilar e testar o firmware em bancada, calibrar `MIC_SHIFT`/`VAD_THRESHOLD` e validar o áudio no MAX98357A e alto-falante.

