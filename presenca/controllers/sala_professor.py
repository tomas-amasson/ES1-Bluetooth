from flask import Blueprint, flash, g, jsonify, redirect, render_template, request, url_for

from presenca.bluetooth import BluetoothService
from presenca.comum import RegraViolada, agora
from presenca.controllers.usuario import exige_perfil
from presenca.db import get_db, transacao
from presenca.models.aula import AulaDAO, EstadoAula
from presenca.models.aula_ao_vivo import AulaAoVivoDAO
from presenca.models.turma import TurmaDAO


bp = Blueprint("sala", __name__, url_prefix="/professor/aulas")
admin_bp = Blueprint("admin_sala", __name__, url_prefix="/admin/aulas")


class SalaVirtualController:
    def __init__(self, db):
        self.db = db
        self.aulas = AulaDAO(db)
        self.salas = AulaAoVivoDAO(db)
        self.bluetooth = BluetoothService(db)

    def iniciar_sala(self, aula_id, professor_ra):
        with transacao(self.db):
            aula = self.aulas.do_professor(aula_id, professor_ra)
            turma = TurmaDAO(self.db).consultar_turma(aula.turma_id)
            quando = agora()
            if not aula.pode_alterar() or not turma.permite_agendar or not aula.esta_no_horario(quando):
                raise RegraViolada("Só é possível iniciar uma aula agendada dentro do seu horário.", 409)
            if self.salas.professor_possui_sala_ativa(professor_ra):
                raise RegraViolada("Encerre a sala que já está aberta antes de começar outra.", 409)
            sala = self.salas.abrir(aula, quando.isoformat())
            self.aulas.atualizar_estado(aula_id, EstadoAula.INICIADA)
            self.bluetooth.iniciar_emissao(sala)

    def consultar_sala(self, aula_id, professor_ra=None):
        aula = self.aulas.consultar(aula_id) if professor_ra is None else self.aulas.do_professor(aula_id, professor_ra)
        sala = self.salas.consultar(aula_id)
        if sala is None:
            raise RegraViolada("Esta aula ainda não tem uma sala virtual.", 404)
        return aula, sala

    def encerrar_sala(self, aula_id, professor_ra, confirmacao):
        if confirmacao != "sim":
            raise RegraViolada("Confirme o encerramento da aula.")
        with transacao(self.db):
            aula, sala = self.consultar_sala(aula_id, professor_ra)
            if aula.estado != EstadoAula.INICIADA or not sala.esta_aberta():
                raise RegraViolada("A sala já está encerrada.", 409)
            self.salas.encerrar(sala, agora())
            self.bluetooth.parar_emissao(sala)
            self.aulas.atualizar_estado(aula_id, EstadoAula.ENCERRADA)


@bp.post("/<int:aula_id>/iniciar")
@exige_perfil("professor")
def iniciar(aula_id):
    SalaVirtualController(get_db()).iniciar_sala(aula_id, g.usuario.ra)
    flash("A sala virtual está aberta para os alunos.")
    return redirect(url_for("sala.painel", aula_id=aula_id), code=303)


@bp.get("/<int:aula_id>/sala")
@exige_perfil("professor")
def painel(aula_id):
    return painel_sala(aula_id, g.usuario.ra, "professor.turma", "sala.status")


@admin_bp.get("/<int:aula_id>/sala")
@exige_perfil("administrador")
def painel_admin(aula_id):
    return painel_sala(aula_id, None, "admin.turma", "admin_sala.status_admin")


def painel_sala(aula_id, professor_ra, rota_agenda, rota_status):
    controller = SalaVirtualController(get_db())
    aula, sala = controller.consultar_sala(aula_id, professor_ra)
    alunos = controller.salas.alunos(aula_id)
    return render_template(
        "professor/sala.html", aula=aula, sala=sala, alunos=alunos,
        total=sum(aluno["na_sala"] for aluno in alunos),
        rota_agenda=rota_agenda, rota_status=rota_status, pode_encerrar=professor_ra is not None,
    )


@bp.get("/<int:aula_id>/sala/status")
@exige_perfil("professor")
def status(aula_id):
    return status_sala(aula_id, g.usuario.ra)


@admin_bp.get("/<int:aula_id>/sala/status")
@exige_perfil("administrador")
def status_admin(aula_id):
    return status_sala(aula_id, None)


def status_sala(aula_id, professor_ra):
    controller = SalaVirtualController(get_db())
    _, sala = controller.consultar_sala(aula_id, professor_ra)
    if not sala.esta_aberta():
        return jsonify(aberta=False, presentes=0)
    alunos = controller.salas.alunos(aula_id)
    return jsonify(
        aberta=True,
        presentes=sum(aluno["na_sala"] for aluno in alunos),
        lista_html=render_template("professor/lista_alunos.html", alunos=alunos),
    )


@bp.post("/<int:aula_id>/encerrar")
@exige_perfil("professor")
def encerrar(aula_id):
    SalaVirtualController(get_db()).encerrar_sala(aula_id, g.usuario.ra, request.form.get("confirmacao"))
    flash("Aula encerrada. A lista de presença foi consolidada.")
    return redirect(url_for("sala.painel", aula_id=aula_id), code=303)
