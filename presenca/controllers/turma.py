import re
import sqlite3

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from presenca.comum import RegraViolada, agora
from presenca.controllers.usuario import exige_perfil
from presenca.db import get_db, transacao
from presenca.models.aula import AulaDAO
from presenca.models.cancelamento_aula import CancelamentoAula
from presenca.models.turma import MatriculaTurma, TurmaDAO
from presenca.models.usuario import UsuarioDAO, UsuarioModel


bp = Blueprint("admin", __name__, url_prefix="/admin")


class TurmaController:
    def __init__(self, db):
        self.db = db
        self.model = TurmaDAO(db)

    def listar_turmas(self, professor_ra=None):
        return self.model.listar_turmas(professor_ra)

    def consultar_turma(self, turma_id, professor_ra=None):
        if professor_ra is not None:
            return self.model.turma_do_professor(turma_id, professor_ra)
        return self.model.consultar_turma(turma_id)

    def listar_aulas(self, turma_id):
        return AulaDAO(self.db).listar_turma(turma_id)

    def salvar_disciplina(self, dados, disciplina_id=None):
        codigo, nome = dados.get("codigo", "").strip().upper(), dados.get("nome", "").strip()
        if not 1 <= len(codigo) <= 20 or not 1 <= len(nome) <= 120:
            raise RegraViolada("Informe o código e o nome da disciplina.")
        try:
            with transacao(self.db):
                if disciplina_id is not None:
                    disciplina = self.model.consultar_disciplina(disciplina_id)
                    if not disciplina.ativa:
                        raise RegraViolada("A disciplina está inativa.", 409)
                self.model.salvar_disciplina(codigo, nome, disciplina_id)
        except sqlite3.IntegrityError as erro:
            raise RegraViolada("Já existe uma disciplina com este código.", 409) from erro

    def salvar_turma(self, dados, turma_id=None):
        codigo = dados.get("codigo", "").strip().upper()
        semestre = dados.get("semestre", "").strip()
        ras = tuple(dict.fromkeys(re.split(r"[\s,;]+", dados.get("ras", "").strip()))) if turma_id else ()
        ras = tuple(ra for ra in ras if ra)
        if not 1 <= len(codigo) <= 20 or not re.fullmatch(r"[0-9]{4}\.[12]", semestre):
            raise RegraViolada("Informe um código e um semestre no formato AAAA.1 ou AAAA.2.")
        try:
            disciplina_id = int(dados.get("disciplina_id", ""))
        except ValueError as erro:
            raise RegraViolada("Selecione uma disciplina.") from erro

        try:
            with transacao(self.db):
                disciplina = self.model.consultar_disciplina(disciplina_id)
                professor = self.model.professor_por_siape(dados.get("siape", ""))
                if not disciplina.ativa or not professor:
                    raise RegraViolada("Selecione uma disciplina ativa e um professor válido.")
                if turma_id is not None:
                    turma = self.consultar_turma(turma_id)
                    if not turma.permite_agendar:
                        raise RegraViolada("A turma ou a disciplina está inativa.", 409)
                    mudou_vinculo = (disciplina.id, professor["ra"], semestre) != (
                        turma.disciplina_id, turma.professor_ra, turma.semestre,
                    )
                    if mudou_vinculo and self.model.possui_aulas(turma_id):
                        raise RegraViolada(
                            "Turmas com aulas cadastradas preservam disciplina, semestre e professor.", 409
                        )
                for ra in ras:
                    if not re.fullmatch(r"[0-9]{1,20}", ra) or not self.model.aluno_ativo(ra):
                        raise RegraViolada(f"Aluno ativo não encontrado para o RA {ra}.")
                identificador = self.model.salvar_turma(
                    disciplina_id, codigo, semestre, professor["ra"], turma_id,
                )
                for ra in ras:
                    self.model.vincular_aluno(MatriculaTurma(identificador, ra))
                return identificador
        except sqlite3.IntegrityError as erro:
            raise RegraViolada("Já existe uma turma com este código para a disciplina e o semestre.", 409) from erro

    def inativar(self, tipo, identificador, administrador_ra, senha):
        with transacao(self.db):
            auth = UsuarioModel(UsuarioDAO(self.db))
            if not 1 <= len(senha) <= 256 or not auth.validar_senha(administrador_ra, senha):
                raise RegraViolada("Senha do administrador inválida.", 403)
            if tipo == "disciplina":
                self.model.consultar_disciplina(identificador)
                self.model.inativar_disciplina(identificador)
            else:
                self.consultar_turma(identificador)
                self.model.inativar_turma(identificador)
            CancelamentoAula(self.db).cancelar_de_turmas_inativas(agora())


@bp.get("/")
@exige_perfil("administrador")
def painel():
    controller = TurmaController(get_db())
    return render_template(
        "admin/painel.html", turmas=controller.listar_turmas(),
        disciplinas=controller.model.listar_disciplinas(),
    )


@bp.route("/disciplinas/nova", methods=["GET", "POST"])
@bp.route("/disciplinas/<int:disciplina_id>/editar", methods=["GET", "POST"])
@exige_perfil("administrador")
def disciplina(disciplina_id=None):
    controller = TurmaController(get_db())
    item = controller.model.consultar_disciplina(disciplina_id) if disciplina_id else None
    if request.method == "POST":
        controller.salvar_disciplina(request.form, disciplina_id)
        flash("Disciplina salva.")
        return redirect(url_for("admin.painel"), code=303)
    return render_template("admin/disciplina.html", disciplina=item)


@bp.get("/turmas/<int:turma_id>")
@exige_perfil("administrador")
def turma(turma_id):
    controller = TurmaController(get_db())
    return render_template(
        "admin/turma.html", turma=controller.consultar_turma(turma_id),
        alunos=controller.model.alunos_da_turma(turma_id),
        aulas=controller.listar_aulas(turma_id),
    )


@bp.route("/turmas/nova", methods=["GET", "POST"])
@bp.route("/turmas/<int:turma_id>/editar", methods=["GET", "POST"])
@exige_perfil("administrador")
def editar_turma(turma_id=None):
    controller = TurmaController(get_db())
    item = controller.consultar_turma(turma_id) if turma_id else None
    if request.method == "POST":
        identificador = controller.salvar_turma(request.form, turma_id)
        flash("Turma salva.")
        return redirect(url_for("admin.turma", turma_id=identificador), code=303)
    return render_template(
        "admin/editar_turma.html", turma=item,
        disciplinas=controller.model.listar_disciplinas(), professores=controller.model.professores(),
    )


@bp.post("/<any(disciplina,turma):tipo>/<int:identificador>/inativar")
@exige_perfil("administrador")
def inativar(tipo, identificador):
    TurmaController(get_db()).inativar(tipo, identificador, g.usuario.ra, request.form.get("senha", ""))
    mensagens = {
        "disciplina": "Disciplina e turmas vinculadas inativadas. As aulas pendentes foram canceladas.",
        "turma": "Turma inativada. As aulas pendentes foram canceladas.",
    }
    flash(mensagens[tipo])
    return redirect(url_for("admin.painel"), code=303)
