class AgendaDAO:
    def __init__(self, db):
        self.db = db

    def tem_conflito(self, professor_ra, dia, inicio, fim, exceto=None):
        return self.db.execute(
            """SELECT 1 FROM aulas a JOIN turmas t ON t.id = a.turma_id
               WHERE t.professor_ra = ? AND a.dia = ? AND a.estado IN ('AGENDADA', 'INICIADA')
                 AND a.horario_inicio < ? AND a.horario_fim > ?
                 AND (? IS NULL OR a.id != ?)
               LIMIT 1""",
            (professor_ra, dia, fim, inicio, exceto, exceto),
        ).fetchone() is not None

    def cadastrar(self, turma_id, dia, inicio, fim):
        return self.db.execute(
            """INSERT INTO aulas (turma_id, dia, horario_inicio, horario_fim)
               VALUES (?, ?, ?, ?)""",
            (turma_id, dia, inicio, fim),
        ).lastrowid

    def inscrever_matriculados(self, aula_id, turma_id):
        self.db.execute(
            """INSERT INTO inscricoes_aula (aula_id, aluno_ra)
               SELECT ?, m.aluno_ra FROM matriculas_turma m
               JOIN base_institucional b ON b.ra = m.aluno_ra
               WHERE m.turma_id = ? AND b.ativo = 1""",
            (aula_id, turma_id),
        )
