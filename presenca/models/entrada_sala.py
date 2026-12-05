from presenca.models.sala import SalaVirtualDAO


class EntradaSalaDAO(SalaVirtualDAO):
    def registrar_entrada(self, aula_id, aluno_ra, instante):
        # Reenvios do formulário preservam o horário da primeira entrada.
        self.db.execute(
            """INSERT OR IGNORE INTO sessoes_presenca (aula_id, aluno_ra, entrada_em)
               VALUES (?, ?, ?)""",
            (aula_id, aluno_ra, instante),
        )
        return self.consultar_sessao(aula_id, aluno_ra)
