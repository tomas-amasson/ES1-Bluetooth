from datetime import timedelta

from werkzeug.security import generate_password_hash

from presenca.comum import agora
from presenca.db import get_db, transacao
from presenca.models.turma import MatriculaTurma, TurmaDAO


ALUNOS_ES1 = (
    "Camila Ribeiro", "Diego Costa", "Luísa Silva", "Ana Bezerra", "Bruno Martins",
    "Carolina Lima", "Felipe Souza", "Gabriela Santos", "Isabela Rocha", "Lucas Alves",
)


def carregar_demo():
    db = get_db()
    with transacao(db):
        if not db.execute("SELECT 1 FROM base_institucional LIMIT 1").fetchone():
            criar_base_demo(db)
        conta_demo = db.execute(
            """SELECT senha_hash FROM base_institucional
               WHERE ra = '100001' AND email = '100001@exemplo.invalid' AND perfil = 'administrador'"""
        ).fetchone()
        if conta_demo:
            sincronizar_alunos_demo(db, conta_demo["senha_hash"])


def criar_base_demo(db):
    senha = generate_password_hash("Presenca123", method="pbkdf2:sha256")
    usuarios = [
        ("100001", "Ana Ferreira", "administrador", None),
        ("200001", "André Almeida", "professor", "800001"),
        ("200002", "Marina Santos", "professor", "800002"),
    ]
    db.executemany(
        """INSERT INTO base_institucional (ra, nome, email, perfil, siape, senha_hash)
           VALUES (?, ?, ?, ?, ?, ?)""",
        [(ra, nome, f"{ra}@exemplo.invalid", perfil, siape, senha)
         for ra, nome, perfil, siape in usuarios],
    )
    hoje = agora().date()
    semestre = f"{hoje.year}.{1 if hoje.month <= 6 else 2}"
    db.executemany(
        "INSERT INTO disciplinas (id, codigo, nome) VALUES (?, ?, ?)",
        [(1, "ES1", "Engenharia de Software I"), (2, "BD1", "Banco de Dados I")],
    )
    db.executemany(
        """INSERT INTO turmas (id, disciplina_id, codigo, semestre, professor_ra)
           VALUES (?, ?, ?, ?, ?)""",
        [(1, 1, "A", semestre, "200001"), (2, 2, "A", semestre, "200001"),
         (3, 1, "B", semestre, "200002")],
    )
    amanha = hoje + timedelta(days=1)
    depois = hoje + timedelta(days=2)
    db.executemany(
        "INSERT INTO aulas (id, turma_id, dia, horario_inicio, horario_fim) VALUES (?, ?, ?, ?, ?)",
        [(1, 1, hoje, "00:00", "23:59"), (2, 1, amanha, "09:00", "10:00"),
         (3, 1, depois, "14:00", "15:00"), (4, 2, amanha, "11:00", "12:00")],
    )


def sincronizar_alunos_demo(db, senha):
    alunos_es1 = [(str(ra), nome) for ra, nome in enumerate(ALUNOS_ES1, start=300001)]
    contas = alunos_es1 + [("300011", "Tiago Nunes")]
    db.executemany(
        """INSERT INTO base_institucional (ra, nome, email, perfil, senha_hash)
           VALUES (?, ?, ?, 'aluno', ?) ON CONFLICT DO NOTHING""",
        [(ra, nome, f"{ra}@exemplo.invalid", senha) for ra, nome in contas],
    )
    turmas = TurmaDAO(db)
    matriculas = [(1, ra) for ra, _ in alunos_es1] + [(2, "300001"), (3, "300003"), (3, "300011")]
    for turma_id, ra in matriculas:
        demo = db.execute(
            """SELECT 1 FROM base_institucional
               WHERE ra = ? AND email = ra || '@exemplo.invalid' AND perfil = 'aluno' AND ativo = 1""",
            (ra,),
        ).fetchone()
        if demo:
            turmas.vincular_aluno(MatriculaTurma(turma_id, ra))
