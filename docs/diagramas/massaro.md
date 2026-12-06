# P.02 e P.04 — Massaro | Iniciar e encerrar aula

A sala é criada dentro do intervalo agendado. O professor responsável tem somente uma sala aberta por vez. O encerramento registra as saídas e consolida a lista de presença.

## Classes

```mermaid
classDiagram
    direction TB
    class SalaProfessorView["Templates da agenda e sala"]
    class SalaVirtualController {
      +iniciar_sala(aula_id, professor_ra)
      +consultar_sala(aula_id, professor_ra)
      +encerrar_sala(aula_id, professor_ra, confirmacao)
    }
    class AulaDAO {
      +do_professor(aula_id, professor_ra)
      +atualizar_estado(aula_id, estado)
    }
    class Aula {
      +esta_no_horario(quando)
      +pode_alterar()
    }
    class TurmaDAO {
      +consultar_turma(turma_id)
    }
    class SalaVirtualDAO {
      +consultar(aula_id)
    }
    class AulaAoVivoDAO {
      +professor_possui_sala_ativa(professor_ra)
      +abrir(aula, instante)
      +alunos(aula_id)
      +encerrar(sala, quando)
      +fechar(sala, quando)
      +consolidar(sala, quando)
    }
    class SalaVirtual {
      +aberta_em
      +encerrada_em
      +esta_aberta()
    }
    class BluetoothService {
      +iniciar_emissao(sala)
      +parar_emissao(sala)
    }
    SalaProfessorView ..> SalaVirtualController
    SalaVirtualController --> AulaDAO
    SalaVirtualController ..> TurmaDAO
    SalaVirtualController --> AulaAoVivoDAO
    SalaVirtualController --> BluetoothService
    SalaVirtualDAO <|-- AulaAoVivoDAO
    AulaDAO ..> Aula
    SalaVirtualDAO ..> SalaVirtual
    Aula "1" -- "0..1" SalaVirtual
```

## Sequência de abertura

```mermaid
sequenceDiagram
    participant V as Agenda e painel
    participant C as SalaVirtualController
    participant A as AulaDAO
    participant D as AulaAoVivoDAO
    participant B as BluetoothService
    V->>V: Habilitar Iniciar aula quando começar o horário
    V->>C: iniciar_sala(aula, RA)
    C->>A: do_professor(aula, RA)
    C->>C: Conferir turma ativa, horário e estado
    C->>D: professor_possui_sala_ativa(RA)
    alt Abertura permitida
        C->>D: abrir(aula, instante)
        C->>A: atualizar_estado(aula, INICIADA)
        C->>B: iniciar_emissao(sala)
        C-->>V: Abrir painel da sala
        loop A cada 2,5 segundos
            V->>C: Consultar status da sala
            C->>D: alunos(aula)
            C-->>V: Lista da turma com situação e contagem
        end
    else Abertura bloqueada
        C-->>V: Exibir motivo
    end
```

## Sequência de encerramento

```mermaid
sequenceDiagram
    participant V as Painel do professor
    participant C as SalaVirtualController
    participant A as AulaDAO
    participant D as AulaAoVivoDAO
    participant B as BluetoothService
    V->>V: Solicitar confirmação
    V->>C: encerrar_sala(aula, RA, confirmação)
    C->>A: do_professor(aula, RA)
    C->>D: consultar(aula)
    alt Sala aberta e confirmação válida
        C->>D: encerrar(sala, instante)
        D->>D: Registrar saídas e consolidar
        C->>B: parar_emissao(sala)
        C->>A: atualizar_estado(aula, ENCERRADA)
        C-->>V: Exibir lista consolidada
    else Encerramento bloqueado
        C-->>V: Exibir motivo
    end
```

A P.04 usa o diagrama de atividades como referência para a sequência de implementação. A P.02 preserva a relação entre aula e sala virtual e o serviço de emissão. No protótipo, o serviço grava o estado da emissão simulada. A presença consolidada usa 75% do tempo real entre a abertura e o encerramento.

Código [controller](../../presenca/controllers/sala_professor.py), [persistência de sala e presença](../../presenca/models/aula_ao_vivo.py), [painel](../../presenca/templates/professor/sala.html).
