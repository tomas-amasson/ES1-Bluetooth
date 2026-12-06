# Presença Automática por Bluetooth

Protótipo da Sprint de Engenharia de Software I da UFSCar. A aplicação integra login, gestão de turmas, agenda e uma sala virtual de presença em Python, Flask, Jinja e SQLite. Os três perfis usam o mesmo banco.

## Executar

Use Python 3.11 ou superior. Rode os comandos na pasta que contém `app.py`, `requirements.txt` e `Makefile`.

### GitHub Codespaces

1. No GitHub, selecione a branch com o protótipo integrado. Abra **Code → Codespaces** e crie ou abra um Codespace dessa branch. [Como criar um Codespace](https://docs.github.com/en/codespaces/developing-in-a-codespace/creating-a-codespace-for-a-repository).
2. No terminal do Codespace, rode:

   ```bash
   make run
   ```

3. Deixe o terminal aberto. Na aba **Ports**, abra o endereço da porta **5000** no navegador. Se ela não aparecer automaticamente, clique em **Add Port** e digite `5000`. O endereço do site termina em `-5000.app.github.dev`. [Como encaminhar portas](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace).

Na primeira execução, o `Makefile` cria `.venv`, instala as dependências de `requirements.txt` e inicia o Flask. Nas próximas, ele reutiliza o ambiente e atualiza as dependências se `requirements.txt` mudar. Pressione `Ctrl+C` no terminal para parar o servidor.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Abra [http://127.0.0.1:5000](http://127.0.0.1:5000) e mantenha o terminal aberto enquanto usa o site.

### Linux e macOS

Use `make run` e abra [http://127.0.0.1:5000](http://127.0.0.1:5000). Se o `make` não estiver instalado, rode:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

### Se o site não abrir

| O que aparece | O que conferir |
| --- | --- |
| `No rule to make target 'run'` ou `can't open file 'app.py'` | Confira se o terminal está na raiz do projeto e se a branch tem `Makefile` e `app.py`. |
| O navegador não conecta no Codespace | Confira se o Flask está rodando e abra o endereço da porta 5000 pela aba **Ports**. |
| A porta 5000 já está em uso | Pare a outra execução com `Ctrl+C` ou rode `PRESENCA_PORT=5001 make run` no Codespace e abra a porta **5001**. |

## Contas e banco de demonstração

O SQLite cria `instance/presenca.sqlite3` na primeira execução e mantém os horários, avisos e registros de presença nas seguintes.

| Perfil | RA | Senha de demonstração |
| --- | --- | --- |
| Administrador | 100001 | Presenca123 |
| Professor responsável pela turma ES1 A | 200001 | Presenca123 |
| Dez alunos inscritos na turma ES1 A | 300001 a 300010 | Presenca123 |
| Aluno da turma ES1 B sem acesso à turma ES1 A | 300011 | Presenca123 |

Ao reiniciar o aplicativo com uma base de demonstração existente, os novos alunos aparecem nas turmas e nas aulas agendadas ou em andamento. A lista de presença das aulas já encerradas conserva os registros da época.

A base de exemplo inclui uma aula no dia da primeira execução, das 00:00 às 23:59, para a abertura em sala. Se ela já tiver sido encerrada ou se o ensaio ocorrer em outro dia, pare o servidor e use um novo nome de arquivo para o ensaio. O arquivo anterior continua disponível.

No Codespace, Linux ou macOS:

```bash
PRESENCA_DB=instance/ensaio-2.sqlite3 make run
```

No PowerShell:

```powershell
$env:PRESENCA_DB = "instance/ensaio-2.sqlite3"
.\.venv\Scripts\python.exe app.py
```

Os horários são interpretados em `America/Sao_Paulo`. Para ver professor e aluno ao mesmo tempo, abra o site em dois perfis do navegador ou em uma janela normal e outra anônima (`Ctrl+Shift+N` no Chrome ou Edge). Se a porta no Codespace estiver privada, entre também no GitHub com a conta que criou o Codespace em ambas as janelas. Use `Win+←` e `Win+→` no Windows para posicionar as duas janelas lado a lado.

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

## Verificar o fluxo

No Codespace, Linux ou macOS, depois da instalação das dependências:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

No PowerShell:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Os testes exercitam as rotas web e usam uma base SQLite descartável. A suíte cobre os três perfis, o bloqueio de login, matrículas, conflitos de horários, cancelamento e avisos, permissões de entrada, contagem e encerramento da sala.
