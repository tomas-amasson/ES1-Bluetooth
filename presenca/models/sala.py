from dataclasses import dataclass


@dataclass(frozen=True)
class SalaVirtual:
    aula_id: int
    professor_ra: str
    aberta_em: str
    encerrada_em: str | None
    emissao_simulada: int

    def esta_aberta(self):
        return self.encerrada_em is None


@dataclass(frozen=True)
class SessaoPresenca:
    aula_id: int
    aluno_ra: str
    entrada_em: str
    saida_em: str | None
    resposta_simulada: int

    def esta_ativa(self):
        return self.saida_em is None


class SalaVirtualDAO:
    def __init__(self, db):
        self.db = db

    def consultar(self, aula_id):
        linha = self.db.execute(
            "SELECT * FROM salas_virtuais WHERE aula_id = ?", (aula_id,)
        ).fetchone()
        return SalaVirtual(**linha) if linha else None

    def consultar_sessao(self, aula_id, aluno_ra):
        linha = self.db.execute(
            "SELECT * FROM sessoes_presenca WHERE aula_id = ? AND aluno_ra = ?",
            (aula_id, aluno_ra),
        ).fetchone()
        return SessaoPresenca(**linha) if linha else None
