from dataclasses import dataclass

from presenca.comum import RegraViolada


@dataclass(frozen=True)
class Disciplina:
    id: int
    codigo: str
    nome: str
    ativa: int


@dataclass(frozen=True)
class Turma:
    id: int
    disciplina_id: int
    codigo: str
    semestre: str
    professor_ra: str
    ativa: int
    disciplina: str
    disciplina_codigo: str
    disciplina_ativa: int
    professor: str
    siape: str | None

    @property
    def permite_agendar(self):
        return self.ativa and self.disciplina_ativa


@dataclass(frozen=True)
class MatriculaTurma:
    turma_id: int
    aluno_ra: str


class TurmaDAO:
    CONSULTA = """
        SELECT t.*, d.nome AS disciplina, d.codigo AS disciplina_codigo,
               d.ativa AS disciplina_ativa, p.nome AS professor, p.siape
        FROM turmas t JOIN disciplinas d ON d.id = t.disciplina_id
        JOIN base_institucional p ON p.ra = t.professor_ra
    """

    def __init__(self, db):
        self.db = db

    def listar_turmas(self, professor_ra=None):
        if professor_ra is None:
            sql, parametros = "", ()
        else:
            sql, parametros = " WHERE t.professor_ra = ?", (professor_ra,)
        linhas = self.db.execute(
            self.CONSULTA + sql + " ORDER BY t.ativa DESC, d.nome, t.semestre DESC, t.codigo",
            parametros,
        )
        return [Turma(**linha) for linha in linhas]

    def consultar_turma(self, turma_id):
        linha = self.db.execute(self.CONSULTA + " WHERE t.id = ?", (turma_id,)).fetchone()
        if linha is None:
            raise RegraViolada("Turma não encontrada.", 404)
        return Turma(**linha)

    def turma_do_professor(self, turma_id, professor_ra):
        turma = self.consultar_turma(turma_id)
        if turma.professor_ra != professor_ra:
            raise RegraViolada("Você só pode gerenciar suas turmas.", 403)
        return turma

    def listar_disciplinas(self):
        return [
            Disciplina(**linha) for linha in self.db.execute(
                "SELECT * FROM disciplinas ORDER BY ativa DESC, nome"
            )
        ]

    def consultar_disciplina(self, disciplina_id):
        linha = self.db.execute(
            "SELECT * FROM disciplinas WHERE id = ?", (disciplina_id,)
        ).fetchone()
        if linha is None:
            raise RegraViolada("Disciplina não encontrada.", 404)
        return Disciplina(**linha)

    def salvar_disciplina(self, codigo, nome, disciplina_id=None):
        if disciplina_id is None:
            self.db.execute("INSERT INTO disciplinas (codigo, nome) VALUES (?, ?)", (codigo, nome))
        else:
            self.db.execute(
                "UPDATE disciplinas SET codigo = ?, nome = ? WHERE id = ?",
                (codigo, nome, disciplina_id),
            )

    def inativar_disciplina(self, disciplina_id):
        self.db.execute("UPDATE disciplinas SET ativa = 0 WHERE id = ?", (disciplina_id,))
        self.inativar_turmas_de_disciplinas_inativas()

    def inativar_turmas_de_disciplinas_inativas(self):
        self.db.execute(
            """UPDATE turmas SET ativa = 0 WHERE ativa = 1
               AND disciplina_id IN (SELECT id FROM disciplinas WHERE ativa = 0)"""
        )

    def professores(self):
        return self.db.execute(
            """SELECT ra, nome, siape FROM base_institucional
               WHERE perfil = 'professor' AND ativo = 1 ORDER BY nome"""
        ).fetchall()

    def professor_por_siape(self, siape):
        return self.db.execute(
            """SELECT ra FROM base_institucional
               WHERE siape = ? AND perfil = 'professor' AND ativo = 1""",
            (siape,),
        ).fetchone()

    def alunos_da_turma(self, turma_id):
        return self.db.execute(
            """SELECT b.ra, b.nome FROM matriculas_turma m
               JOIN base_institucional b ON b.ra = m.aluno_ra
               WHERE m.turma_id = ? ORDER BY b.nome""",
            (turma_id,),
        ).fetchall()

    def aluno_ativo(self, ra):
        return self.db.execute(
            """SELECT 1 FROM base_institucional
               WHERE ra = ? AND ativo = 1 AND perfil = 'aluno'""",
            (ra,),
        ).fetchone() is not None

    def salvar_turma(self, disciplina_id, codigo, semestre, professor_ra, turma_id=None):
        valores = (disciplina_id, codigo, semestre, professor_ra)
        if turma_id is None:
            return self.db.execute(
                """INSERT INTO turmas (disciplina_id, codigo, semestre, professor_ra)
                   VALUES (?, ?, ?, ?)""",
                valores,
            ).lastrowid
        self.db.execute(
            """UPDATE turmas SET disciplina_id = ?, codigo = ?, semestre = ?, professor_ra = ?
               WHERE id = ?""",
            (*valores, turma_id),
        )
        return turma_id

    def possui_aulas(self, turma_id):
        return self.db.execute(
            "SELECT 1 FROM aulas WHERE turma_id = ? LIMIT 1", (turma_id,)
        ).fetchone() is not None

    def vincular_aluno(self, matricula):
        valores = (matricula.turma_id, matricula.aluno_ra)
        self.db.execute(
            "INSERT OR IGNORE INTO matriculas_turma (turma_id, aluno_ra) VALUES (?, ?)",
            valores,
        )
        self.db.execute(
            """INSERT OR IGNORE INTO inscricoes_aula (aula_id, aluno_ra)
               SELECT id, ? FROM aulas WHERE turma_id = ? AND estado IN ('AGENDADA', 'INICIADA')""",
            (matricula.aluno_ra, matricula.turma_id),
        )

    def inativar_turma(self, turma_id):
        self.db.execute("UPDATE turmas SET ativa = 0 WHERE id = ?", (turma_id,))
