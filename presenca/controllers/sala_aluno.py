from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from presenca.bluetooth import BluetoothService
from presenca.comum import RegraViolada, agora
from presenca.controllers.usuario import exige_perfil
from presenca.db import get_db, transacao
from presenca.models.aula import AulaDAO, EstadoAula
from presenca.models.edicao_aula import EdicaoAulaDAO
from presenca.models.entrada_sala import EntradaSalaDAO


bp = Blueprint("aluno", __name__, url_prefix="/aluno")


class EntradaSalaController:
    def __init__(self, db):
        self.db = db
        self.aulas = AulaDAO(db)
        self.salas = EntradaSalaDAO(db)
        self.bluetooth = BluetoothService(db)

    def listar_aulas_do_aluno(self, aluno_ra):
        return self.aulas.listar_aluno(aluno_ra)

    def consultar_aula(self, aula_id, aluno_ra):
        if not self.aulas.inscricao(aula_id, aluno_ra):
            raise RegraViolada("Não foi possível acessar esta aula. Converse com seu professor.", 403)
        return self.aulas.consultar(aula_id)

    def pode_entrar(self, aula, sala, quando):
        return (
            aula.estado == EstadoAula.INICIADA and sala is not None
            and sala.esta_aberta() and aula.esta_no_horario(quando)
        )

    def entrar(self, aula_id, aluno_ra, bluetooth_ativo):
        with transacao(self.db):
            aula = self.consultar_aula(aula_id, aluno_ra)
            sala = self.salas.consultar(aula_id)
            quando = agora()
            if not self.pode_entrar(aula, sala, quando):
                raise RegraViolada("A sala virtual precisa estar aberta dentro do horário da aula.", 409)
            if not self.bluetooth.esta_disponivel(bluetooth_ativo):
                raise RegraViolada("Ative o Bluetooth simulado para entrar na sala.")
            sessao = self.salas.registrar_entrada(aula_id, aluno_ra, quando.isoformat())
            self.bluetooth.iniciar_resposta(sessao)


@bp.get("/")
@exige_perfil("aluno")
def painel():
    db = get_db()
    return render_template(
        "aluno/painel.html", aulas=EntradaSalaController(db).listar_aulas_do_aluno(g.usuario.ra),
        notificacoes=EdicaoAulaDAO(db).notificacoes_do_aluno(g.usuario.ra),
    )


@bp.get("/aulas/<int:aula_id>")
@exige_perfil("aluno")
def aula(aula_id):
    controller = EntradaSalaController(get_db())
    item = controller.consultar_aula(aula_id, g.usuario.ra)
    sala = controller.salas.consultar(aula_id)
    sessao = controller.salas.consultar_sessao(aula_id, g.usuario.ra)
    return render_template(
        "aluno/aula.html", aula=item, sessao=sessao,
        pode_entrar=controller.pode_entrar(item, sala, agora()),
    )


@bp.post("/aulas/<int:aula_id>/entrar")
@exige_perfil("aluno")
def entrar(aula_id):
    EntradaSalaController(get_db()).entrar(aula_id, g.usuario.ra, request.form.get("bluetooth") == "sim")
    flash("Entrada confirmada. Sua presença está sendo contabilizada.")
    return redirect(url_for("aluno.aula", aula_id=aula_id), code=303)
