import os
from pathlib import Path
import secrets

from flask import Flask, g, render_template, request, session
from werkzeug.exceptions import HTTPException

from presenca.comum import RegraViolada, agora, data_br, dia_semana, instante_br, relogio
from presenca.controllers import aula, edicao_aula, sala_aluno, sala_professor, turma, usuario
from presenca.db import fechar_db, get_db, iniciar_db, transacao
from presenca.demo import carregar_demo
from presenca.models.cancelamento_aula import CancelamentoAula
from presenca.models.turma import TurmaDAO


def create_app(config=None):
    app = Flask("presenca")
    app.config.from_mapping(
        DATABASE=os.environ.get("PRESENCA_DB", str(Path(__file__).parent / "instance" / "presenca.sqlite3")),
        SECRET_KEY=os.environ.get("PRESENCA_SECRET") or secrets.token_hex(32),
        DEMO=os.environ.get("PRESENCA_DEMO", "1") == "1",
        CLOCK=relogio,
        MAX_CONTENT_LENGTH=64 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if config:
        app.config.update(config)

    for blueprint in (
        usuario.bp, turma.bp, aula.bp, edicao_aula.bp, sala_professor.bp, sala_aluno.bp,
        edicao_aula.admin_bp, sala_professor.admin_bp,
    ):
        app.register_blueprint(blueprint)

    app.teardown_appcontext(fechar_db)
    app.jinja_env.filters.update(data_br=data_br, dia_semana=dia_semana, instante_br=instante_br)

    @app.before_request
    def validar_formulario():
        if request.method == "POST":
            token = session.get("csrf")
            recebido = request.form.get("_csrf", "")
            if not token or not recebido.isascii() or not secrets.compare_digest(token, recebido):
                raise RegraViolada("O formulário expirou. Abra a página novamente para tentar.", 400)

    @app.before_request
    def atualizar_agenda():
        if g.get("usuario") and request.endpoint and request.endpoint != "static":
            CancelamentoAula(get_db()).cancelar_expiradas(agora())

    @app.context_processor
    def contexto():
        def token_csrf():
            if "csrf" not in session:
                session["csrf"] = secrets.token_urlsafe(32)
            return session["csrf"]

        return {"token_csrf": token_csrf}

    @app.errorhandler(RegraViolada)
    def erro_regra(erro):
        app.logger.info("Operação recusada em %s (%s)", request.path, erro.status)
        return render_template("erro.html", mensagem=str(erro)), erro.status

    @app.errorhandler(HTTPException)
    def erro_http(erro):
        mensagens = {
            404: "Não encontramos esta página.",
            405: "Este endereço não aceita a operação enviada.",
            413: "O formulário excede o tamanho permitido.",
        }
        mensagem = mensagens.get(erro.code, "Não foi possível concluir a solicitação.")
        return render_template("erro.html", mensagem=mensagem), erro.code

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    with app.app_context():
        iniciar_db()
        if app.config["DEMO"]:
            carregar_demo()
        db = get_db()
        quando = agora()
        cancelamento = CancelamentoAula(db)
        with transacao(db):
            TurmaDAO(db).inativar_turmas_de_disciplinas_inativas()
            cancelamento.cancelar_de_turmas_inativas(quando)
        cancelamento.cancelar_expiradas(quando)
    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PRESENCA_PORT", "5000")))
