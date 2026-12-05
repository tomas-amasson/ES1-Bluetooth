class EdicaoAulaDAO:
    def __init__(self, db):
        self.db = db

    def reagendar(self, aula_id, dia, inicio, fim):
        self.db.execute(
            """UPDATE aulas SET dia = ?, horario_inicio = ?, horario_fim = ? WHERE id = ?""",
            (dia, inicio, fim, aula_id),
        )

    def expiradas(self, quando):
        return self.db.execute(
            """SELECT id FROM aulas WHERE estado = 'AGENDADA'
               AND (dia, horario_fim) <= (?, ?)""",
            (quando.date().isoformat(), quando.strftime("%H:%M")),
        ).fetchall()

    def de_turmas_inativas(self):
        return self.db.execute(
            """SELECT a.id FROM aulas a JOIN turmas t ON t.id = a.turma_id
               WHERE t.ativa = 0 AND a.estado IN ('AGENDADA', 'INICIADA')"""
        ).fetchall()

    def notificar_inscritos(self, aula_id, instante):
        self.db.execute(
            """INSERT INTO notificacoes (aula_id, aluno_ra, tipo, criada_em)
               SELECT aula_id, aluno_ra, 'CANCELAMENTO', ?
               FROM inscricoes_aula WHERE aula_id = ?""",
            (instante, aula_id),
        )

    def notificacoes_do_aluno(self, aluno_ra):
        return self.db.execute(
            """SELECT n.criada_em, a.id AS aula_id, a.dia, a.horario_inicio, d.nome AS disciplina
               FROM notificacoes n JOIN aulas a ON a.id = n.aula_id
               JOIN turmas t ON t.id = a.turma_id JOIN disciplinas d ON d.id = t.disciplina_id
               WHERE n.aluno_ra = ? AND n.tipo = 'CANCELAMENTO'
               ORDER BY n.criada_em DESC, a.dia, a.horario_inicio""",
            (aluno_ra,),
        ).fetchall()
