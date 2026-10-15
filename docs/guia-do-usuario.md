# Guia do usuário

## Login

1. Abra `/login/`.
2. Informe usuário e senha.
3. Após autenticar, use o menu para acessar Dashboard, Talk, Histórico e Rede.

Após o login, o sistema gera uma saudação personalizada com o nome cadastrado, por exemplo: “Olá, Ana. Seja bem-vinda de volta ao PurpleAssistant. Estou pronta para conversar com você. O que você gostaria de fazer hoje?”. O áudio é reproduzido ao abrir o dashboard. Se o navegador bloquear a reprodução automática, clique em **Ouvir saudação**.

Usuários com perfil `admin` também acessam a tela de logs e gerenciamento de usuários.

## Conversar por texto

1. Abra `/talk/`.
2. Digite a mensagem no campo inferior.
3. Clique em enviar.
4. A resposta aparece na conversa e o áudio pode ser reproduzido no navegador.

A barra lateral agrupa as interações por data. O histórico pertence ao usuário logado.

## Conversar por voz

1. Permita acesso ao microfone quando o navegador solicitar.
2. Pressione o botão de microfone.
3. Fale e solte o botão para finalizar.
4. O navegador envia `gravacao.webm` para `/assistantapi/transcribe/`.
5. O backend transcreve o arquivo localmente com Faster-Whisper.
6. O texto reconhecido é inserido na conversa e enviado para processamento.

Se a transcrição falhar, consulte a mensagem exibida e os logs em `/reportscontent/`. Verifique a permissão do microfone, o espaço disponível para o modelo local e os parâmetros `WHISPER_*`.

## Dashboard

O dashboard mostra interações do usuário, taxa de sucesso, entradas por texto/áudio, duração média, atividade diária, distribuição dos logs e status recente do ESP32.

## Histórico

A tela `/history/` permite consultar perguntas, respostas, status, dispositivo, categoria e tipo de entrada.

## Configuração de rede

A tela `/networkconfig/` mostra o último status recebido do ESP32. O dispositivo deve conseguir alcançar o host e a porta do Django na mesma rede.

## Logs

Administradores acessam `/reportscontent/`. Os registros indicam tipo, origem, mensagem, detalhes e horário. Os eventos não são apenas logs de terminal: são salvos no banco em `SystemLog`.
