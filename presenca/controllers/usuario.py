from datetime import datetime, timedelta
from functools import wraps
import re

from flask import Blueprint, current_app, g, redirect, render_template, request, session, url_for

from presenca.comum import RegraViolada, agora
from presenca.db import get_db, transacao
from presenca.models.usuario import UsuarioDAO, UsuarioModel


bp = Blueprint("usuario", __name__)
PERFIS = {"aluno": "aluno.painel", "professor": "professor.painel", "administrador": "admin.painel"}


class UsuarioController:
    def __init__(self, db):
        self.db = db
        self.dao = UsuarioDAO(db)
        self.model = UsuarioModel(self.dao)

    def login(self, ra, senha):
        if not re.fullmatch(r"[0-9]{1,20}", ra) or not 1 <= len(senha) <= 256:
            return "RA ou senha inválidos.", 400

        with transacao(self.db):
            instante = agora()
            tentativa = self.dao.tentativas(ra)
            falhas = tentativa["falhas"] if tentativa else 0
            if tentativa and tentativa["bloqueado_ate"]:
                if instante < datetime.fromisoformat(tentativa["bloqueado_ate"]):
                    return "Muitas tentativas. Aguarde cinco minutos para tentar novamente.", 429
                falhas = 0

            if self.model.validar_senha(ra, senha):
                self.dao.vincular(ra, instante.isoformat())
                self.dao.limpar_tentativas(ra)
                return None, 200

            falhas += 1
            bloqueado_ate = (instante + timedelta(minutes=5)).isoformat() if falhas >= 3 else None
            self.dao.registrar_falha(ra, falhas, bloqueado_ate)
            if bloqueado_ate:
                return "Muitas tentativas. Aguarde cinco minutos para tentar novamente.", 429
            return "RA ou senha inválidos.", 401


@bp.before_app_request
def carregar_usuario():
    ra = session.get("ra")
    g.usuario = UsuarioDAO(get_db()).usuario_vinculado(ra) if ra else None


def exige_perfil(perfil):
    def decorar(funcao):
        @wraps(funcao)
        def protegida(*args, **kwargs):
            if g.usuario is None:
                return redirect(url_for("usuario.login", _external=False), code=303)
            if g.usuario.perfil != perfil:
                raise RegraViolada("Seu perfil não tem acesso a esta página.", 403)
            return funcao(*args, **kwargs)
        return protegida
    return decorar


@bp.get("/")
def inicio():
    destino = PERFIS[g.usuario.perfil] if g.usuario else "usuario.login"
    return redirect(url_for(destino))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.usuario:
        return redirect(url_for("usuario.inicio"), code=303)
    if request.method == "POST":
        ra = request.form.get("ra", "").strip()
        erro, status = UsuarioController(get_db()).login(ra, request.form.get("senha", ""))
        if erro:
            current_app.logger.info("Login recusado com código %s", status)
            return render_template("usuario/login.html", erro=erro, ra=ra), status
        session.clear()
        session["ra"] = ra
        return redirect(url_for("usuario.inicio"), code=303)
    return render_template("usuario/login.html")


@bp.post("/sair")
def sair():
    session.clear()
    return redirect(url_for("usuario.login"), code=303)
