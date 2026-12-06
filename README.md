# Presença Automática por Bluetooth

Protótipo da Sprint de Engenharia de Software I da UFSCar. A aplicação integra login, gestão de turmas, agenda e uma sala virtual de presença em Python, Flask, Jinja e SQLite. Os três perfis usam o mesmo banco.

## Executar

Na pasta `presenca-bluetooth`, com Python 3.11 ou superior:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Abra [http://127.0.0.1:5000](http://127.0.0.1:5000). No macOS ou Linux, use `.venv/bin/python` nos dois últimos comandos. O SQLite cria `instance/presenca.sqlite3` na primeira execução e mantém horários, avisos e presenças nas seguintes.

| Perfil | RA | Senha de demonstração |
| --- | --- | --- |
| Administrador | 100001 | Presenca123 |
| Professor responsável pela turma ES1 A | 200001 | Presenca123 |
| Dez alunos inscritos na turma ES1 A | 300001 a 300010 | Presenca123 |
| Aluno da turma ES1 B sem acesso à turma ES1 A | 300011 | Presenca123 |

Ao reiniciar o aplicativo com uma base de demonstração existente, os novos alunos aparecem nas turmas e nas aulas agendadas ou em andamento. A lista de presença das aulas já encerradas conserva os registros da época.

A base de exemplo inclui uma aula no dia da primeira execução, das 00:00 às 23:59, para a abertura em sala. Se ela já tiver sido encerrada ou se o ensaio ocorrer em outro dia, use um novo arquivo de demonstração. O arquivo anterior continua disponível.

```powershell
$env:PRESENCA_DB = "instance/ensaio-2.sqlite3"
.\.venv\Scripts\python.exe app.py
```

Os horários são interpretados em `America/Sao_Paulo`. No Chrome ou Edge, entre como professor em uma janela normal e use `Ctrl+Shift+N` para abrir uma janela anônima e entrar como aluno. Use `Win+←` e `Win+→` no Windows para posicionar as duas janelas lado a lado.

## Roteiro de demonstração

| Ordem | Integrante | O que mostrar na tela | Diagrama e trecho de código |
| --- | --- | --- | --- |
| 1 | Tomás | Tentar uma senha incorreta e entrar como aluno. O bloqueio de cinco minutos aparece após três falhas. Se for mostrar o bloqueio, use o RA 300011 para preservar a conta da demonstração integrada. | [U.01](docs/diagramas/tomas.md) · `UsuarioController.login` |
| 2 | João | Como administrador, abrir **Ver aulas** em uma turma. Cadastrar uma disciplina, criar uma turma, vincular o RA 300001 e inativar um cadastro de ensaio confirmando a senha. | [AD.05](docs/diagramas/joao.md) · `TurmaController.listar_aulas`, `salvar_turma` e `inativar` |
| 3 | Fernando | Como professor, abrir ES1, turma A, e cadastrar uma aula para amanhã, das 12:00 às 13:00, em uma base nova. Repetir o horário para mostrar a validação de conflito. | [P.01](docs/diagramas/fernando.md) · `AulaController.cadastrar_aula` e `validar_horario` |
| 4 | Leo | Editar a aula recém-criada para 13:00–14:00. Selecioná-la em **Cancelar aulas**, confirmar e conferir o aviso no painel do aluno. | [P.10](docs/diagramas/leo.md) · `EdicaoAulaController.editar_horario` e `cancelar_aulas` |
| 5 | Massaro | Assim que o horário começar, o botão **Iniciar aula** fica disponível na agenda. Abrir a sala e mostrar a lista de alunos da turma. | [P.02](docs/diagramas/massaro.md#sequência-de-abertura) · `SalaVirtualController.iniciar_sala` |
| 6 | David | Na outra janela, abrir a aula do dia como RA 300001, ativar o Bluetooth simulado e clicar em **Entrar na sala**. Mostrar o horário da entrada, o status **Na sala** e o contador do professor subindo para 1. | [AL.01](docs/diagramas/david.md) · `EntradaSalaController.entrar` |
| 7 | Massaro | Confirmar o encerramento. Mostrar os horários de entrada e saída, a permanência e a situação de cada aluno. No navegador do aluno, atualizar a página para mostrar a saída. | [P.04](docs/diagramas/massaro.md#sequência-de-encerramento) · `SalaVirtualController.encerrar_sala` |

Cada página de diagramas tem o recorte de classes, a sequência e os links para o código da história. Os diagramas estão em Mermaid e são renderizados no GitHub.

## Arquitetura e fidelidade ao projeto

| Camada | Local | Responsabilidade |
| --- | --- | --- |
| Model | [`presenca/models`](presenca/models) | Entidades, regras de estado e consultas dos DAOs. |
| View | [`presenca/templates`](presenca/templates) e [`presenca/static`](presenca/static) | Telas HTML por perfil, formulários e atualização da lista e do contador da sala. |
| Controller | [`presenca/controllers`](presenca/controllers) | Rotas por perfil, validação, coordenação dos modelos e transações. |
| Persistência | [`presenca/schema.sql`](presenca/schema.sql) | Chaves, estados e relacionamentos no SQLite. |

A cadeia `Disciplina → Turma → Aula → SalaVirtual → SessaoPresenca` preserva a relação entre o cadastro e a execução. Há até uma sala por aula e até uma sala aberta por professor. O papel de aluno, professor ou administrador é um atributo do usuário institucional, representado pela mesma classe `UsuarioComLogin`. Nos diagramas do código, as Views são templates e as operações de persistência ficam nos DAOs.

- **U.01 e AL.01/P.02**. A base institucional e os sinais Bluetooth são simulados. A senha é verificada por hash PBKDF2. O aluno sinaliza a disponibilidade do Bluetooth no formulário.
- **AD.05**. O administrador consulta a agenda em **Ver aulas**, edita horários agendados e acompanha o painel das salas abertas. A inativação da disciplina inativa todas as turmas vinculadas e cancela as aulas agendadas e em andamento. A inativação de uma turma aplica o cancelamento às aulas dela. O histórico das aulas já encerradas é preservado.
- **P.01**. O cadastro usa uma data específica. Somente aulas agendadas ou em andamento do mesmo professor reservam horário. A agenda mantém as aulas encerradas disponíveis para consulta.
- **P.10**. O cancelamento em lote é transacional e os avisos ficam no painel do aluno. Aulas que chegam ao término sem serem iniciadas são canceladas quando o aplicativo atualiza a agenda. A página do professor se atualiza ao término do horário.
- **P.04**. O documento de referência traz um diagrama de atividades. O diagrama de sequência desta entrega registra a implementação do mesmo fluxo. A consolidação considera presente quem permaneceu pelo menos 75% do tempo em que a sala esteve aberta.

Especificação da equipe [Requisitos ES1 - Sprint 2](https://docs.google.com/document/d/1tBCkgs6vJMQnGqSFbE9XSqnuWPPSIZ3FkxrRlcrgOH8/edit?tab=t.0).

## Divisão dos commits

A publicação da Sprint usa oito commits na branch `sprint-3-equipe`. Tomás inclui a base compartilhada no primeiro commit. Rafael inclui a integração no último. O aplicativo fica disponível para execução integrada ao final da sequência.

| Ordem | Integrante | Estória | Mudança |
| --- | --- | --- | --- |
| 1 | Tomás Amarante Masson, commit 1 | U.01 | `chore(U.01): preparar base MVC e modelo de login` |
| 2 | Tomás Amarante Masson, commit 2 | U.01 | `feat(U.01): autenticar por RA e senha` |
| 3 | João de Antoni, commit 1 | AD.05 | `feat(AD.05): gerenciar disciplinas, turmas e matrículas` |
| 4 | Fernando Piccinini, commit 1 | P.01 | `feat(P.01): cadastrar aulas e validar horários` |
| 5 | Leonardo Pissolati, commit 1 | P.10 | `feat(P.10): editar e cancelar aulas agendadas` |
| 6 | David Merlin, commit 1 | AL.01 | `feat(AL.01): registrar entrada do aluno na sala` |
| 7 | Rafael Massaro, commit 1 | P.02 | `feat(P.02): iniciar sala e mostrar presença ao vivo` |
| 8 | Rafael Massaro, commit 2 | P.04 | `feat(P.04): encerrar sala e integrar o protótipo` |

## Verificar o fluxo

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Os testes exercitam as rotas web e usam uma base SQLite descartável. A suíte cobre os três perfis, o bloqueio de login, matrículas, conflitos de horários, cancelamento e avisos, permissões de entrada, contagem e encerramento da sala.
