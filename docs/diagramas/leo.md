# P.10 — Leo | Editar e cancelar aula agendada

O professor pode corrigir horários e cancelar aulas agendadas da própria turma. O administrador usa o mesmo formulário de edição. Os avisos de cancelamento aparecem no painel dos alunos inscritos.

## Classes

```mermaid
classDiagram
    direction TB
    class EdicaoView["Templates de horário e cancelamento"]
    class AulaController {
      +consultar_aula(aula_id, professor_ra)
      +validar_horario(professor_ra, dados, exceto)
    }
    class EdicaoAulaController {
      +consultar_agendada(aula_id, professor_ra)
      +editar_horario(aula_id, professor_ra, dados)
      +cancelar_aulas(turma_id, professor_ra, aula_ids, confirmacao)
    }
    class AulaDAO {
      +consultar(aula_id)
      +do_professor(aula_id, professor_ra)
    }
    class Aula {
      +estado
      +pode_alterar()
    }
    class EdicaoAulaDAO {
      +reagendar(aula_id, dia, inicio, fim)
      +notificar_inscritos(aula_id, instante)
      +notificacoes_do_aluno(aluno_ra)
    }
    class CancelamentoAula {
      +cancelar(aula_id, quando)
      +cancelar_expiradas(quando)
    }
    EdicaoView ..> EdicaoAulaController
    AulaController <|-- EdicaoAulaController
    AulaController --> AulaDAO
    AulaDAO ..> Aula
    EdicaoAulaController --> EdicaoAulaDAO
    EdicaoAulaController ..> CancelamentoAula
    CancelamentoAula --> AulaDAO
    CancelamentoAula --> EdicaoAulaDAO
```

## Sequência

```mermaid
sequenceDiagram
    actor P as Professor
    participant V as Agenda e formulários
    participant C as EdicaoAulaController
    participant A as AulaDAO
    participant E as EdicaoAulaDAO
    alt Editar
        P->>V: Informar novo horário e salvar
        V->>C: editar_horario(aula, RA, dados)
        C->>A: do_professor(aula, RA)
        A-->>C: Aula atual
        C->>C: Checar estado e validar_horario
        alt Edição permitida
            C->>E: reagendar(aula, dia, início, fim)
            C-->>V: Horário atualizado
        else Edição bloqueada
            C-->>V: Exibir motivo
        end
    else Cancelar
        P->>V: Selecionar aulas e confirmar
        V->>C: cancelar_aulas(turma, RA, aulas, confirmação)
        loop Por aula selecionada
            C->>A: do_professor(aula, RA)
            alt Aula pertence à turma e está agendada
                C->>C: Delegar cancelamento e aviso a CancelamentoAula
            else Cancelamento bloqueado
                C-->>V: Reverter lote e exibir motivo
            end
        end
        C-->>V: Lote confirmado se todas as aulas forem válidas
    end
```

O calendário aparece como agenda agrupada por data com seleção múltipla. O controller de edição reutiliza as validações e consultas do `AulaController`. A edição administrativa usa a agenda do professor responsável para verificar conflitos. A rotina de atualização do aplicativo delega ao `CancelamentoAula` as aulas que chegaram ao horário de término sem iniciar.

Código [controller](../../presenca/controllers/edicao_aula.py), [persistência e avisos](../../presenca/models/edicao_aula.py), [seleção](../../presenca/templates/professor/cancelar.html).
