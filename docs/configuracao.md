# Configuração, ambiente e segurança

## Variáveis de ambiente

O arquivo [`purpleassistant/purpleassistant/settings.py`](../purpleassistant/purpleassistant/settings.py) lê atualmente:

```env
GEMINI_API_KEY=sua_chave_gemini
WHISPER_MODEL=small
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
WHISPER_CPU_THREADS=4
WHISPER_BEAM_SIZE=5
```

O modelo Faster-Whisper é baixado na primeira transcrição e reutilizado pelo cache local. Com a configuração padrão, ele roda em CPU usando quantização `int8`. Para uma máquina com GPU compatível, os valores podem ser ajustados, por exemplo, para `WHISPER_DEVICE=cuda` e `WHISPER_COMPUTE_TYPE=float16`.

O Docker Compose usa `purpleassistant/.env` através de `env_file`.

## Configurações atuais

- `DEBUG=True`.
- `ALLOWED_HOSTS=['*']`.
- `CORS_ALLOW_ALL_ORIGINS=True`.

### Requisitos adicionais do Live Interaction

- Configure `GEMINI_API_KEY` com acesso ao modelo `gemini-3.8-live`.
- Use HTTPS ou `localhost` para que o navegador permita `getUserMedia`.
- Mantenha a chave permanente somente no backend; o navegador recebe apenas o token efÃªmero de uso Ãºnico.
- Permita conexÃµes WSS ao endpoint do Gemini Live.
- Em produÃ§Ã£o, defina `CSRF_TRUSTED_ORIGINS` e restrinja CORS Ã  origem da aplicaÃ§Ã£o.
- SQLite em `purpleassistant/db.sqlite3`.
- `LANGUAGE_CODE='pt-br'`.
- `TIME_ZONE='America/Cuiaba'`.
- `MEDIA_ROOT=BASE_DIR / 'media'`.
- `STATIC_ROOT=BASE_DIR / 'staticfiles'`.

Essas opções são convenientes para desenvolvimento, mas não devem ser copiadas para produção sem revisão.

## Checklist de produção

- Definir `SECRET_KEY` por ambiente e remover o segredo hardcoded.
- Definir `DEBUG=False`.
- Restringir `ALLOWED_HOSTS`.
- Configurar `CSRF_TRUSTED_ORIGINS` com HTTPS.
- Restringir CORS a origens conhecidas.
- Proteger APIs do ESP32 com token ou rede privada.
- Não expor `/login/api/users/` sem autenticação e autorização.
- Usar banco gerenciado em vez do SQLite para múltiplos processos.
- Servir mídia com política de acesso apropriada.
- Rotacionar `GEMINI_API_KEY` se houver suspeita de exposição.

## Dependência do modelo local

O pacote `faster-whisper` baixa os arquivos públicos do modelo na primeira execução. O Docker persiste esse cache no volume `whisper_cache`, evitando novo download a cada reinicialização do container. O áudio enviado pelo usuário é processado localmente pelo backend e não é enviado ao Gemini para transcrição.
