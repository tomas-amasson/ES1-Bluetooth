from dataclasses import dataclass
from enum import StrEnum

from presenca.comum import RegraViolada, data_hora


class EstadoAula(StrEnum):
    AGENDADA = "AGENDADA"
    INICIADA = "INICIADA"
    ENCERRADA = "ENCERRADA"
    CANCELADA = "CANCELADA"


@dataclass(frozen=True)
class Aula:
    id: int
    turma_id: int
    dia: str
    horario_inicio: str
    horario_fim: str
    estado: EstadoAula
    professor_ra: str
    professor: str
    turma: str
    disciplina: str

    @property
    def inicio_previsto(self):
        return data_hora(self.dia, self.horario_inicio)

    @property
    def fim_previsto(self):
        return data_hora(self.dia, self.horario_fim)

    def esta_no_horario(self, quando):
        return self.inicio_previsto <= quando < self.fim_previsto

    def pode_alterar(self):
        return self.estado == EstadoAula.AGENDADA


@dataclass(frozen=True)
class InscricaoAula:
    aula_id: int
    aluno_ra: str


class AulaDAO:
    CONSULTA = """
        SELECT a.*, t.professor_ra, t.codigo AS turma, d.nome AS disciplina,
               p.nome AS professor
        FROM aulas a
        JOIN turmas t ON t.id = a.turma_id
        JOIN disciplinas d ON d.id = t.disciplina_id
        JOIN base_institucional p ON p.ra = t.professor_ra
    """

    def __init__(self, db):
        self.db = db

    @staticmethod
    def _montar(linha):
        dados = dict(linha)
        dados["estado"] = EstadoAula(dados["estado"])
        return Aula(**dados)

    def listar_turma(self, turma_id):
        linhas = self.db.execute(
            self.CONSULTA + " WHERE a.turma_id = ? ORDER BY a.dia, a.horario_inicio",
            (turma_id,),
        )
        return [self._montar(linha) for linha in linhas]

    def listar_aluno(self, aluno_ra):
        linhas = self.db.execute(
            self.CONSULTA + """
            JOIN inscricoes_aula i ON i.aula_id = a.id
            JOIN matriculas_turma m ON m.turma_id = a.turma_id AND m.aluno_ra = i.aluno_ra
            WHERE i.aluno_ra = ?
            ORDER BY a.dia, a.horario_inicio
            """,
            (aluno_ra,),
        )
        return [self._montar(linha) for linha in linhas]

    def consultar(self, aula_id):
        linha = self.db.execute(self.CONSULTA + " WHERE a.id = ?", (aula_id,)).fetchone()
        if linha is None:
            raise RegraViolada("Aula não encontrada.", 404)
        return self._montar(linha)

    def do_professor(self, aula_id, professor_ra):
        aula = self.consultar(aula_id)
        if aula.professor_ra != professor_ra:
            raise RegraViolada("Você só pode gerenciar as aulas das suas turmas.", 403)
        return aula

    def inscricao(self, aula_id, aluno_ra):
        linha = self.db.execute(
            """SELECT i.aula_id, i.aluno_ra FROM inscricoes_aula i
               JOIN aulas a ON a.id = i.aula_id
               JOIN matriculas_turma m ON m.turma_id = a.turma_id AND m.aluno_ra = i.aluno_ra
               WHERE i.aula_id = ? AND i.aluno_ra = ?""",
            (aula_id, aluno_ra),
        ).fetchone()
        return InscricaoAula(**linha) if linha else None

    def atualizar_estado(self, aula_id, estado):
        self.db.execute("UPDATE aulas SET estado = ? WHERE id = ?", (estado, aula_id))
