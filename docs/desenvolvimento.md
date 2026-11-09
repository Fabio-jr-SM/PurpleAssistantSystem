# Desenvolvimento e manutenção

## Preparar ambiente

```powershell
cd purpleassistant
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
```

## Comandos úteis

```powershell
python manage.py runserver
python manage.py makemigrations
python manage.py migrate
python manage.py check
python manage.py test
python manage.py collectstatic
```

## Onde alterar cada recurso

| Necessidade | Local |
|---|---|
| Nova rota de API | `apps/assistantapi/urls.py` e `views.py` |
| Integração com IA | `apps/assistantapi/services/` |
| Nova métrica | `apps/dashboard/views.py` e template do dashboard |
| Histórico | `apps/history/` e `apps/talk/` |
| Logs de negócio | `apps/reportscontent/utils.py` e `SystemLog` |
| Frontend de conversa | `templates/talk/talk.html` e `static/js/talk.js` |
| Live Interaction | `apps/assistantapi/services/chat_service.py`, `apps/assistantapi/views.py`, `templates/talk/talk.html` e `static/js/talk.js` |
| Configuração Django | `purpleassistant/settings.py` |

## Convenções

- Mantenha regras externas nos serviços, não dentro dos templates.
- Valide payloads antes de chamar o provedor de IA.
- Registre erros sem salvar chaves, senhas ou tokens.
- Use `request.user` quando o evento tiver usuário autenticado.
- Ao criar ou alterar models, gere migração.
- Atualize a documentação da API quando alterar uma rota.

## Checklist de uma alteração

1. Reproduza o problema ou descreva o comportamento esperado.
2. Altere o menor conjunto de arquivos possível.
3. Execute `python manage.py check`.
4. Execute testes focados e depois a suíte completa.
5. Verifique `git diff --check`.
6. Atualize a documentação e os exemplos de payload.
