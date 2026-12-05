from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from presenca.comum import RegraViolada, agora
from presenca.controllers.aula import AulaController
from presenca.controllers.usuario import exige_perfil
from presenca.db import get_db, transacao
from presenca.models.cancelamento_aula import CancelamentoAula
from presenca.models.edicao_aula import EdicaoAulaDAO


bp = Blueprint("edicao", __name__, url_prefix="/professor")
admin_bp = Blueprint("admin_edicao", __name__, url_prefix="/admin")


class EdicaoAulaController(AulaController):
    def __init__(self, db):
        super().__init__(db)
        self.edicoes = EdicaoAulaDAO(db)

    def consultar_agendada(self, aula_id, professor_ra=None):
        aula = self.aulas.consultar(aula_id) if professor_ra is None else self.consultar_aula(aula_id, professor_ra)
        if not aula.pode_alterar():
            raise RegraViolada("Somente aulas agendadas podem ser editadas ou canceladas.", 409)
        return aula

    def editar_horario(self, aula_id, professor_ra, dados):
        with transacao(self.db):
            aula = self.consultar_agendada(aula_id, professor_ra)
            turma = self.turmas.consultar_turma(aula.turma_id, professor_ra)
            if not turma.permite_agendar:
                raise RegraViolada("Uma turma inativa não pode ter aulas reagendadas.", 409)
            dia, inicio, fim = self.validar_horario(aula.professor_ra, dados, exceto=aula_id)
            self.edicoes.reagendar(aula_id, dia, inicio, fim)
            return aula.turma_id

    def cancelar_aulas(self, turma_id, professor_ra, aula_ids, confirmacao):
        if confirmacao != "sim" or not aula_ids:
            raise RegraViolada("Selecione ao menos uma aula e confirme o cancelamento.")
        with transacao(self.db):
            self.turmas.consultar_turma(turma_id, professor_ra)
            quando = agora()
            cancelamento = CancelamentoAula(self.db)
            for aula_id in dict.fromkeys(aula_ids):
                aula = self.consultar_agendada(aula_id, professor_ra)
                if aula.turma_id != turma_id:
                    raise RegraViolada("Selecione apenas aulas da turma aberta.", 403)
                cancelamento.cancelar(aula.id, quando)


@bp.route("/aulas/<int:aula_id>/editar", methods=["GET", "POST"])
@exige_perfil("professor")
def editar(aula_id):
    return editar_formulario(aula_id, g.usuario.ra, "professor.turma")


@admin_bp.route("/aulas/<int:aula_id>/editar", methods=["GET", "POST"])
@exige_perfil("administrador")
def editar_admin(aula_id):
    return editar_formulario(aula_id, None, "admin.turma")


def editar_formulario(aula_id, professor_ra, rota_agenda):
    controller = EdicaoAulaController(get_db())
    if request.method == "POST":
        turma_id = controller.editar_horario(aula_id, professor_ra, request.form)
        flash("Horário atualizado.")
        return redirect(url_for(rota_agenda, turma_id=turma_id), code=303)
    aula = controller.consultar_agendada(aula_id, professor_ra)
    turma = controller.turmas.consultar_turma(aula.turma_id, professor_ra)
    return render_template(
        "professor/horario.html", aula=aula, turma=turma, hoje=agora().date().isoformat(),
        rota_agenda=rota_agenda,
    )


@bp.route("/turmas/<int:turma_id>/aulas/cancelar", methods=["GET", "POST"])
@exige_perfil("professor")
def cancelar(turma_id):
    controller = EdicaoAulaController(get_db())
    if request.method == "POST":
        try:
            aulas_ids = [int(valor) for valor in request.form.getlist("aulas")]
        except ValueError as erro:
            raise RegraViolada("A seleção de aulas é inválida.") from erro
        controller.cancelar_aulas(turma_id, g.usuario.ra, aulas_ids, request.form.get("confirmacao"))
        flash("Cancelamento registrado. Os alunos inscritos foram notificados no sistema.")
        return redirect(url_for("professor.turma", turma_id=turma_id), code=303)
    turma = controller.turmas.consultar_turma(turma_id, g.usuario.ra)
    aulas = [aula for aula in controller.listar_aulas(turma_id) if aula.pode_alterar()]
    return render_template("professor/cancelar.html", turma=turma, aulas=aulas)
