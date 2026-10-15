# Configuração, ambiente e segurança

## Variáveis de ambiente

O arquivo [`purpleassistant/purpleassistant/settings.py`](../purpleassistant/purpleassistant/settings.py) lê atualmente:

```env
GEMINI_API_KEY=sua_chave_gemini
```

O Docker Compose usa `purpleassistant/.env` através de `env_file`.

## Configurações atuais

- `DEBUG=True`.
- `ALLOWED_HOSTS=['*']`.
- `CORS_ALLOW_ALL_ORIGINS=True`.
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
