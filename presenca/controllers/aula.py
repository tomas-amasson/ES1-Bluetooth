from datetime import date, time
import re

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from presenca.comum import RegraViolada, agora, data_hora
from presenca.controllers.turma import TurmaController
from presenca.controllers.usuario import exige_perfil
from presenca.db import get_db, transacao
from presenca.models.agenda import AgendaDAO
from presenca.models.aula import AulaDAO


bp = Blueprint("professor", __name__, url_prefix="/professor")


class AulaController:
    def __init__(self, db):
        self.db = db
        self.agenda = AgendaDAO(db)
        self.aulas = AulaDAO(db)
        self.turmas = TurmaController(db)

    def listar_aulas(self, turma_id):
        return self.aulas.listar_turma(turma_id)

    def consultar_aula(self, aula_id, professor_ra):
        return self.aulas.do_professor(aula_id, professor_ra)

    def validar_horario(self, professor_ra, dados, exceto=None):
        dia = dados.get("dia", "")
        inicio, fim = dados.get("inicio", ""), dados.get("fim", "")
        try:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", dia):
                raise ValueError
            if not all(re.fullmatch(r"[0-9]{2}:[0-9]{2}", h) for h in (inicio, fim)):
                raise ValueError
            date.fromisoformat(dia)
            if time.fromisoformat(fim) <= time.fromisoformat(inicio):
                raise RegraViolada("O término deve ser posterior ao início da aula.")
        except ValueError as erro:
            raise RegraViolada("Informe uma data e horários válidos.") from erro
        if data_hora(dia, inicio) < agora().replace(second=0, microsecond=0):
            raise RegraViolada("Escolha um horário de início a partir do minuto atual.")
        if self.agenda.tem_conflito(professor_ra, dia, inicio, fim, exceto):
            raise RegraViolada("O horário coincide com outra aula do professor.", 409)
        return dia, inicio, fim

    def cadastrar_aula(self, turma_id, professor_ra, dados):
        with transacao(self.db):
            turma = self.turmas.consultar_turma(turma_id, professor_ra)
            if not turma.permite_agendar:
                raise RegraViolada("Só turmas de disciplinas ativas podem receber aulas.", 409)
            dia, inicio, fim = self.validar_horario(professor_ra, dados)
            aula_id = self.agenda.cadastrar(turma_id, dia, inicio, fim)
            self.agenda.inscrever_matriculados(aula_id, turma_id)
            return aula_id


@bp.get("/")
@exige_perfil("professor")
def painel():
    controller = TurmaController(get_db())
    return render_template("professor/painel.html", turmas=controller.listar_turmas(g.usuario.ra))


@bp.get("/turmas/<int:turma_id>")
@exige_perfil("professor")
def turma(turma_id):
    controller = AulaController(get_db())
    item = controller.turmas.consultar_turma(turma_id, g.usuario.ra)
    return render_template(
        "professor/turma.html", turma=item, aulas=controller.listar_aulas(turma_id), quando=agora(),
    )


@bp.route("/turmas/<int:turma_id>/aulas/nova", methods=["GET", "POST"])
@exige_perfil("professor")
def cadastrar(turma_id):
    controller = AulaController(get_db())
    item = controller.turmas.consultar_turma(turma_id, g.usuario.ra)
    if request.method == "POST":
        controller.cadastrar_aula(turma_id, g.usuario.ra, request.form)
        flash("Aula cadastrada. A sala poderá ser aberta no horário agendado.")
        return redirect(url_for("professor.turma", turma_id=turma_id), code=303)
    return render_template(
        "professor/horario.html", turma=item, aula=None, hoje=agora().date().isoformat(),
    )
