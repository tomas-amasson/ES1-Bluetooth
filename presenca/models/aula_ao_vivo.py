from presenca.models.sala import SalaVirtualDAO


class AulaAoVivoDAO(SalaVirtualDAO):
    def professor_possui_sala_ativa(self, professor_ra):
        return self.db.execute(
            """SELECT 1 FROM salas_virtuais
               WHERE professor_ra = ? AND encerrada_em IS NULL""",
            (professor_ra,),
        ).fetchone() is not None

    def abrir(self, aula, instante):
        self.db.execute(
            "INSERT INTO salas_virtuais (aula_id, professor_ra, aberta_em) VALUES (?, ?, ?)",
            (aula.id, aula.professor_ra, instante),
        )
        return self.consultar(aula.id)

    def fechar(self, sala, quando):
        instante = quando.isoformat()
        self.db.execute(
            "UPDATE sessoes_presenca SET saida_em = ? WHERE aula_id = ? AND saida_em IS NULL",
            (instante, sala.aula_id),
        )
        self.db.execute(
            "UPDATE salas_virtuais SET encerrada_em = ? WHERE aula_id = ?",
            (instante, sala.aula_id),
        )

    def alunos(self, aula_id):
        return self.db.execute(
            """SELECT b.ra, b.nome, s.entrada_em, s.saida_em, r.percentual, r.presente,
                      (s.entrada_em IS NOT NULL AND s.saida_em IS NULL) AS na_sala
               FROM inscricoes_aula i JOIN base_institucional b ON b.ra = i.aluno_ra
               LEFT JOIN sessoes_presenca s ON s.aula_id = i.aula_id AND s.aluno_ra = i.aluno_ra
               LEFT JOIN resultados_presenca r ON r.aula_id = i.aula_id AND r.aluno_ra = i.aluno_ra
               WHERE i.aula_id = ? ORDER BY b.nome, b.ra""",
            (aula_id,),
        ).fetchall()
