# Modelo de dados

## Diagrama de classes

```mermaid
classDiagram
    class User {
        +int id
        +string username
        +string email
        +bool is_active
    }
    class Profile {
        +string role
        +string department
        +string status
    }
    class InteractionHistory {
        +int id
        +text question
        +text response
        +datetime timestamp
        +string status
        +string input_type
        +float duration
        +string device
        +string category
        +file audio_file
    }
    class ESP32Audio {
        +int id
        +text text
        +file audio_file
        +datetime created_at
        +bool delivered
        +datetime delivered_at
    }
    class SystemLog {
        +int id
        +string type
        +string source
        +string message
        +text details
        +datetime timestamp
    }
    class DeviceStatus {
        +int id
        +string status
        +string ip
        +string signal
        +datetime last_seen
    }
    class WifiConfig {
        +int id
        +string ssid
        +string password
        +datetime updated_at
    }

    User "1" --> "0..1" Profile : possui
    User "1" --> "0..*" InteractionHistory : cria
    User "1" --> "0..*" ESP32Audio : solicita
    User "1" --> "0..*" SystemLog : origina
```

## Entidades

- `InteractionHistory`: pergunta, resposta, origem do input, status, duração, categoria e arquivo de áudio associado.
- `ESP32Audio`: áudio TTS pendente para o dispositivo. `delivered` e `delivered_at` evitam reentrega.
- `SystemLog`: auditoria e diagnóstico. Tipos atuais: `info`, `warning` e `error`.
- `Profile`: papel e departamento associados ao usuário Django.
- `DeviceStatus`: último heartbeat/status recebido do ESP32.
- `WifiConfig`: configuração armazenada de rede.

## Regras importantes

- O histórico da tela Talk é filtrado pelo usuário autenticado.
- A tela de relatórios é restrita a usuários cujo `Profile.role` seja `admin`.
- Arquivos ficam sob `MEDIA_ROOT`; em desenvolvimento, `MEDIA_URL` é servido pelas URLs do Django.
- Usuários e logs usam `SET_NULL` em relações opcionais para preservar o registro quando um usuário é removido.
