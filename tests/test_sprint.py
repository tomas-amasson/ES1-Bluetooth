from datetime import datetime, timedelta
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from app import create_app
from presenca.comum import FUSO
from presenca.db import get_db


RAS_ES1_A = tuple(str(ra) for ra in range(300001, 300011))


class SprintTest(unittest.TestCase):
    def setUp(self):
        self.pasta = TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.quando = datetime(2026, 12, 4, 10, tzinfo=FUSO)
        self.config = {
            "TESTING": True, "DEMO": True,
            "DATABASE": str(Path(self.pasta.name) / "teste.sqlite3"),
            "CLOCK": lambda: self.quando,
        }
        self.app = create_app(self.config)

    def post(self, cliente, rota, dados=None, origem=None, seguir=False):
        if origem:
            pagina = cliente.get(origem)
            self.assertEqual(pagina.status_code, 200)
        with cliente.session_transaction() as sessao:
            token = sessao["csrf"]
        return cliente.post(rota, data={"_csrf": token, **(dados or {})}, follow_redirects=seguir)

    def login(self, ra, senha="Presenca123"):
        cliente = self.app.test_client()
        resposta = self.post(cliente, "/login", {"ra": ra, "senha": senha}, "/login", True)
        self.assertEqual(resposta.status_code, 200)
        return cliente

    def consultar(self, sql, parametros=()):
        with self.app.app_context():
            return [tuple(linha) for linha in get_db().execute(sql, parametros)]

    def assertTexto(self, resposta, texto):
        self.assertIn(texto, resposta.get_data(as_text=True))

    def test_login_por_perfil_e_bloqueio_persistente(self):
        cliente = self.app.test_client()
        dados = {"ra": "300001", "senha": "senha-errada"}
        for tentativa in (401, 401, 429):
            resposta = self.post(cliente, "/login", dados, "/login")
            self.assertEqual(resposta.status_code, tentativa)
        outro = self.app.test_client()
        dados["senha"] = "Presenca123"
        self.assertEqual(self.post(outro, "/login", dados, "/login").status_code, 429)
        self.quando += timedelta(minutes=5)
        aluno = self.login("300001")
        self.assertTexto(aluno.get("/aluno/"), "Minhas aulas")
        self.assertEqual(aluno.get("/admin/").status_code, 403)
        self.assertEqual(self.consultar("SELECT ra FROM usuarios"), [("300001",)])
        self.assertEqual(self.post(aluno, "/sair").status_code, 303)
        self.assertEqual(aluno.get("/aluno/").location, "/login")

    def test_administrador_cria_edita_e_inativa_disciplina_e_turma(self):
        admin = self.login("100001")
        rota_disciplina = "/admin/disciplinas/nova"
        dados_disciplina = {"codigo": "IHC", "nome": "Interação Humano-Computador"}
        self.assertEqual(self.post(admin, rota_disciplina, dados_disciplina).status_code, 303)
        self.assertEqual(self.post(admin, rota_disciplina, dados_disciplina).status_code, 409)
        disciplina_id = self.consultar("SELECT id FROM disciplinas WHERE codigo='IHC'")[0][0]
        dados_disciplina["nome"] = "Interação e Design"
        self.assertEqual(self.post(admin, f"/admin/disciplinas/{disciplina_id}/editar", dados_disciplina).status_code, 303)
        dados = {"disciplina_id": disciplina_id, "codigo": "C", "semestre": "2026.2", "siape": "800001"}
        resultado = self.post(admin, "/admin/turmas/nova", dados)
        self.assertEqual(resultado.status_code, 303)
        identificador = int(re.search(r"/(\d+)$", resultado.location).group(1))
        caminho = f"/admin/turmas/{identificador}"
        self.assertTexto(admin.get(caminho), "Nenhum aluno vinculado")
        self.assertTexto(admin.get(caminho), "Nenhuma aula cadastrada.")
        self.assertEqual(self.post(admin, caminho + "/editar", {**dados, "ras": "300003, 999999"}).status_code, 400)
        self.assertEqual(self.consultar("SELECT aluno_ra FROM matriculas_turma WHERE turma_id=?", (identificador,)), [])
        dados.update(codigo="D", ras="300003, 300003")
        self.assertEqual(self.post(admin, caminho + "/editar", dados).status_code, 303)
        self.assertTexto(admin.get(caminho), "Luísa Silva")
        inativar = f"/admin/turma/{identificador}/inativar"
        self.assertEqual(self.post(admin, inativar, {"senha": "incorreta"}).status_code, 403)
        self.assertEqual(self.post(admin, inativar, {"senha": "Presenca123"}).status_code, 303)
        self.assertEqual(self.post(admin, f"/admin/disciplina/{disciplina_id}/inativar", {"senha": "Presenca123"}).status_code, 303)
        self.assertEqual(self.consultar("SELECT codigo, ativa FROM turmas WHERE id=?", (identificador,)), [("D", 0)])

    def test_administrador_consulta_agenda_de_cada_turma(self):
        admin = self.login("100001")
        professor = self.login("200001")
        self.assertTexto(admin.get("/admin/"), "/admin/turmas/1#aulas")
        pagina = admin.get("/admin/turmas/1")
        self.assertTexto(pagina, "Agenda da turma")
        self.assertTexto(pagina, "00:00–23:59")
        self.assertNotIn("11:00–12:00", pagina.get_data(as_text=True))
        self.assertTexto(admin.get("/admin/turmas/2"), "11:00–12:00")
        self.assertNotIn("Iniciar aula", pagina.get_data(as_text=True))
        self.assertEqual(professor.get("/admin/turmas/1").status_code, 403)
        self.assertEqual(self.post(professor, "/professor/aulas/1/iniciar").status_code, 303)
        self.assertTexto(admin.get("/admin/turmas/1"), "Sala aberta")
        self.assertTexto(admin.get("/admin/turmas/1"), "/admin/aulas/1/sala")
        sala = admin.get("/admin/aulas/1/sala")
        self.assertTexto(sala, "Alunos da turma")
        self.assertNotIn("Encerrar aula", sala.get_data(as_text=True))
        self.assertEqual(professor.get("/admin/aulas/1/sala").status_code, 403)

        aluno = self.login("300001")
        self.assertEqual(self.post(aluno, "/aluno/aulas/1/entrar", {"bluetooth": "sim"}).status_code, 303)
        self.assertEqual(admin.get("/admin/aulas/1/sala/status").json["presentes"], 1)
        self.assertEqual(aluno.get("/admin/aulas/1/sala/status").status_code, 403)

    def test_administrador_edita_aula_usando_a_agenda_do_professor(self):
        admin = self.login("100001")
        professor = self.login("200001")
        rota = "/admin/aulas/2/editar"
        self.assertTexto(admin.get("/admin/turmas/1"), rota)
        self.assertTexto(admin.get(rota), "Editar horário")
        self.assertEqual(professor.get(rota).status_code, 403)
        dados = {"dia": "2026-12-05", "inicio": "11:00", "fim": "12:00"}
        self.assertEqual(self.post(admin, rota, dados).status_code, 409)
        resposta = self.post(admin, rota, {**dados, "inicio": "12:00", "fim": "13:00"})
        self.assertEqual(resposta.location, "/admin/turmas/1")
        self.assertTexto(professor.get("/professor/turmas/1"), "12:00–13:00")
        self.assertEqual(self.post(professor, "/professor/aulas/1/iniciar").status_code, 303)
        self.assertEqual(admin.get("/admin/aulas/1/editar").status_code, 409)

    def test_inativar_disciplina_cancela_aulas_e_fecha_sala(self):
        admin = self.login("100001")
        professor = self.login("200001")
        self.assertEqual(self.post(professor, "/professor/aulas/1/iniciar").status_code, 303)
        self.quando += timedelta(minutes=1)
        self.assertEqual(
            self.post(professor, "/professor/aulas/1/encerrar", {"confirmacao": "sim"}).status_code, 303,
        )
        outra_turma = "/professor/turmas/3/aulas/nova"
        dados = {"dia": "2026-12-07", "inicio": "10:00", "fim": "11:00"}
        self.assertEqual(self.post(self.login("200002"), outra_turma, dados).status_code, 303)
        anterior = self.consultar("SELECT * FROM resultados_presenca WHERE aula_id = 1 ORDER BY aluno_ra")
        self.quando = datetime(2026, 12, 5, 9, 5, tzinfo=FUSO)
        self.assertEqual(self.post(professor, "/professor/aulas/2/iniciar").status_code, 303)
        aluno = self.login("300001")
        self.assertEqual(self.post(aluno, "/aluno/aulas/2/entrar", {"bluetooth": "sim"}).status_code, 303)

        inativar = "/admin/disciplina/1/inativar"
        self.assertEqual(self.post(admin, inativar, {"senha": "incorreta"}).status_code, 403)
        self.assertEqual(admin.get("/admin/aulas/2/sala/status").json["presentes"], 1)
        for _ in range(2):
            self.assertEqual(self.post(admin, inativar, {"senha": "Presenca123"}).status_code, 303)

        self.assertEqual(self.consultar("SELECT ativa FROM disciplinas WHERE id = 1"), [(0,)])
        self.assertEqual(self.consultar("SELECT ativa FROM turmas ORDER BY id"), [(0,), (1,), (0,)])
        self.assertEqual(
            self.consultar("SELECT estado FROM aulas ORDER BY id"),
            [("ENCERRADA",), ("CANCELADA",), ("CANCELADA",), ("AGENDADA",), ("CANCELADA",)],
        )
        self.assertEqual(self.consultar("SELECT * FROM resultados_presenca ORDER BY aluno_ra"), anterior)
        self.assertEqual(self.consultar("SELECT encerrada_em, emissao_simulada FROM salas_virtuais WHERE aula_id = 2"),
                         [(self.quando.isoformat(), 0)])
        self.assertEqual(self.consultar("SELECT saida_em FROM sessoes_presenca WHERE aula_id = 2"),
                         [(self.quando.isoformat(),)])
        self.assertEqual(admin.get("/admin/aulas/2/sala/status").json, {"aberta": False, "presentes": 0})
        self.assertTexto(admin.get("/admin/aulas/2/sala"), "Aula cancelada")
        self.assertTexto(aluno.get("/aluno/aulas/2"), "Esta aula foi cancelada")
        self.assertEqual(self.consultar("SELECT COUNT(*) FROM notificacoes WHERE aula_id IN (2, 3, 5)"), [(22,)])

    def test_cadastro_de_horario_valida_conflito_e_matricula(self):
        professor = self.login("200001")
        rota = "/professor/turmas/1/aulas/nova"
        dados = {"dia": "2026-12-05", "inicio": "12:00", "fim": "13:00"}
        for alteracao, status in [
            ({"dia": "2026-12-03"}, 400),
            ({"dia": "2026-12-05", "inicio": "13:00", "fim": "12:00"}, 400),
            ({"inicio": "10:30", "fim": "11:30"}, 409),
        ]:
            self.assertEqual(self.post(professor, rota, {**dados, **alteracao}).status_code, status)
        self.assertEqual(self.post(professor, rota, dados, rota).status_code, 303)
        aula = self.consultar("SELECT id FROM aulas WHERE turma_id=1 AND horario_inicio='12:00'")[0][0]
        self.assertEqual(
            self.consultar("SELECT aluno_ra FROM inscricoes_aula WHERE aula_id=? ORDER BY aluno_ra", (aula,)),
            [(ra,) for ra in RAS_ES1_A],
        )
        self.assertEqual(self.post(self.login("200002"), rota, dados).status_code, 403)

    def test_edicao_e_cancelamento_com_aviso_e_revalidacao_atomica(self):
        professor = self.login("200001")
        rota = "/professor/aulas/2/editar"
        dados = {"dia": "2026-12-05", "inicio": "08:00", "fim": "09:00"}
        self.assertEqual(self.post(professor, rota, dados, rota).status_code, 303)
        self.assertEqual(self.consultar("SELECT horario_inicio FROM aulas WHERE id=2"), [("08:00",)])
        self.assertEqual(self.post(professor, rota, {**dados, "inicio": "11:00", "fim": "12:00"}).status_code, 409)
        cancelar = "/professor/turmas/1/aulas/cancelar"
        self.assertEqual(self.post(professor, cancelar, {"aulas": ["2", "3"]}, cancelar).status_code, 400)
        self.assertEqual(self.post(professor, cancelar, {"aulas": ["2", "4"], "confirmacao": "sim"}).status_code, 403)
        self.assertEqual(self.consultar("SELECT COUNT(*) FROM notificacoes"), [(0,)])
        self.assertEqual(
            self.post(professor, cancelar, {"aulas": ["2", "3"], "confirmacao": "sim"}).status_code,
            303,
        )
        self.assertTexto(self.login("300001").get("/aluno/"), "Avisos de cancelamento")
        self.assertEqual(self.consultar("SELECT COUNT(*) FROM notificacoes"), [(20,)])
        self.assertEqual(self.post(professor, rota, dados).status_code, 409)

    def test_abertura_entrada_contador_e_encerramento(self):
        professor = self.login("200001")
        aluno = self.login("300001")
        entrar = "/aluno/aulas/1/entrar"
        iniciar = "/professor/aulas/1/iniciar"
        encerrar = "/professor/aulas/1/encerrar"
        painel = "/professor/aulas/1/sala"
        status = painel + "/status"
        self.assertEqual(self.post(aluno, entrar, {"bluetooth": "sim"}).status_code, 409)
        self.assertEqual(self.post(professor, "/professor/aulas/2/iniciar").status_code, 409)
        self.assertEqual(self.post(self.login("200002"), iniciar).status_code, 403)
        self.assertEqual(self.post(professor, iniciar, origem="/professor/turmas/1").status_code, 303)
        self.assertEqual(self.post(professor, iniciar).status_code, 409)
        pagina = professor.get(painel)
        self.assertTexto(pagina, "Alunos da turma")
        self.assertTexto(pagina, "Camila Ribeiro")
        self.assertTexto(pagina, "Diego Costa")
        self.assertEqual(pagina.get_data(as_text=True).count("Fora da sala"), 10)
        self.assertEqual(aluno.get(status).status_code, 403)
        self.assertEqual(self.post(aluno, entrar).status_code, 400)
        self.assertEqual(self.post(self.login("300011"), entrar, {"bluetooth": "sim"}).status_code, 403)
        self.quando += timedelta(minutes=2)
        self.assertTexto(
            self.post(aluno, entrar, {"bluetooth": "sim"}, "/aluno/aulas/1", True),
            "Entrada confirmada",
        )
        entrada = self.consultar("SELECT entrada_em FROM sessoes_presenca")
        self.quando += timedelta(minutes=2)
        self.assertEqual(self.post(aluno, entrar, {"bluetooth": "sim"}).status_code, 303)
        self.assertEqual(self.consultar("SELECT entrada_em FROM sessoes_presenca"), entrada)
        atualizacao = professor.get(status).json
        self.assertTrue(atualizacao["aberta"])
        self.assertEqual(atualizacao["presentes"], 1)
        self.assertRegex(atualizacao["lista_html"], r"(?s)RA 300001</small></div>\s+<span[^>]*>Na sala</span>")
        self.assertRegex(atualizacao["lista_html"], r"(?s)RA 300002</small></div>\s+<span[^>]*>Fora da sala</span>")
        self.assertNotIn("RA 300011", atualizacao["lista_html"])
        self.assertEqual(self.post(professor, encerrar).status_code, 400)
        self.quando += timedelta(minutes=6)
        self.assertTexto(self.post(professor, encerrar, {"confirmacao": "sim"}, seguir=True), "Lista consolidada")
        self.assertEqual(professor.get(status).json, {"aberta": False, "presentes": 0})
        self.assertEqual(
            self.consultar("SELECT aluno_ra, segundos, percentual, presente FROM resultados_presenca ORDER BY aluno_ra"),
            [("300001", 480, 80.0, 1)] + [(ra, 0, 0.0, 0) for ra in RAS_ES1_A[1:]],
        )
        self.assertTexto(aluno.get("/aluno/aulas/1"), "Saída registrada")
        self.assertEqual(self.post(aluno, entrar, {"bluetooth": "sim"}).status_code, 409)
        self.assertEqual(self.post(professor, iniciar).status_code, 409)
        self.assertEqual(self.post(professor, encerrar, {"confirmacao": "sim"}).status_code, 409)

    def test_matricula_em_aula_aberta_aparece_na_lista(self):
        professor = self.login("200001")
        self.assertEqual(self.post(professor, "/professor/aulas/1/iniciar").status_code, 303)
        admin = self.login("100001")
        dados = {"disciplina_id": "1", "codigo": "A", "semestre": "2026.2", "siape": "800001", "ras": "300011"}
        self.assertEqual(self.post(admin, "/admin/turmas/1/editar", dados).status_code, 303)
        status = "/professor/aulas/1/sala/status"
        self.assertIn("Tiago Nunes", professor.get(status).json["lista_html"])
        aluno = self.login("300011")
        self.assertEqual(aluno.get("/aluno/aulas/1").status_code, 200)

        with self.app.app_context():
            get_db().execute("DELETE FROM inscricoes_aula WHERE aula_id = 1 AND aluno_ra = '300011'")
        self.app = create_app(self.config)
        professor = self.login("200001")
        self.assertIn("Tiago Nunes", professor.get(status).json["lista_html"])

    def test_encerrar_aula_libera_o_horario_para_cadastrar_e_editar(self):
        professor = self.login("200001")
        rota = "/professor/turmas/1/aulas/nova"
        dados = {"dia": "2026-12-04", "inicio": "10:00", "fim": "10:30"}
        self.assertEqual(self.post(professor, "/professor/aulas/1/iniciar").status_code, 303)
        self.quando += timedelta(seconds=30)
        self.assertEqual(self.post(professor, rota, dados).status_code, 409)
        self.assertEqual(
            self.post(professor, "/professor/aulas/1/encerrar", {"confirmacao": "sim"}).status_code,
            303,
        )
        self.assertEqual(self.post(professor, rota, dados).status_code, 303)
        self.assertEqual(self.post(professor, rota, dados).status_code, 409)
        self.assertEqual(
            self.post(professor, "/professor/aulas/2/editar", {**dados, "inicio": "10:30", "fim": "11:00"}).status_code,
            303,
        )
        self.assertEqual(self.consultar("SELECT estado FROM aulas WHERE id = 1"), [("ENCERRADA",)])
        self.assertEqual(self.consultar("SELECT COUNT(*) FROM resultados_presenca WHERE aula_id = 1"), [(10,)])

    def test_agenda_exibe_disponibilidade_nos_limites_do_horario(self):
        professor = self.login("200001")
        estados = [
            (8, 59, "Aguardando horário", False),
            (9, 0, "Iniciar aula", True),
        ]
        for hora, minuto, rotulo, disponivel in estados:
            self.quando = datetime(2026, 12, 5, hora, minuto, tzinfo=FUSO)
            pagina = professor.get("/professor/turmas/1")
            self.assertEqual(pagina.status_code, 200)
            self.assertTexto(pagina, "/static/agenda.js")
            formulario = re.search(
                r'<form method="post" action="/professor/aulas/2/iniciar">(.*?)</form>',
                pagina.get_data(as_text=True), re.S,
            )
            self.assertIsNotNone(formulario)
            botao = formulario.group(1)
            self.assertIn(f">{rotulo}</button>", botao)
            self.assertEqual(" disabled>" in botao, not disponivel)

        self.assertEqual(self.post(professor, "/professor/aulas/2/iniciar").status_code, 303)

    def test_aula_expira_no_fim_do_horario_se_nao_foi_iniciada(self):
        professor = self.login("200001")
        self.assertEqual(self.post(professor, "/professor/aulas/1/iniciar").status_code, 303)
        aluno = self.login("300001")
        self.quando = datetime(2026, 12, 5, 9, 59, 59, tzinfo=FUSO)
        self.assertTexto(professor.get("/professor/turmas/1"), "Iniciar aula")
        self.assertEqual(self.consultar("SELECT estado FROM aulas WHERE id = 2"), [("AGENDADA",)])
        self.quando += timedelta(seconds=1)
        self.assertTexto(professor.get("/professor/turmas/1"), "Cancelada")
        self.assertEqual(self.post(professor, "/professor/aulas/2/iniciar").status_code, 409)
        self.assertEqual(self.consultar("SELECT estado FROM aulas WHERE id IN (1, 2, 4) ORDER BY id"),
                         [("INICIADA",), ("CANCELADA",), ("AGENDADA",)])
        self.assertTexto(aluno.get("/aluno/"), "Avisos de cancelamento")
        self.assertEqual(self.consultar("SELECT COUNT(*) FROM notificacoes WHERE aula_id = 2"), [(10,)])

    def test_ultimo_ra_demo_pode_entrar_na_sala(self):
        professor = self.login("200001")
        self.assertEqual(self.post(professor, "/professor/aulas/1/iniciar").status_code, 303)
        aluno = self.login("300010")
        self.assertEqual(
            self.post(aluno, "/aluno/aulas/1/entrar", {"bluetooth": "sim"}).status_code,
            303,
        )

    def test_bloqueio_de_duas_salas_e_persistencia_apos_reabrir_app(self):
        professor = self.login("200001")
        self.assertEqual(self.post(professor, "/professor/aulas/1/iniciar").status_code, 303)
        self.quando += timedelta(days=1)
        self.quando = self.quando.replace(hour=9, minute=10)
        recriado = create_app(self.config)
        self.app = recriado
        professor = self.login("200001")
        resposta = self.post(professor, "/professor/aulas/2/iniciar")
        self.assertEqual(resposta.status_code, 409)
        self.assertTexto(resposta, "Encerre a sala que já está aberta")
        self.assertEqual(self.consultar("SELECT aula_id FROM salas_virtuais"), [(1,)])

    def test_requisicao_sem_csrf_nao_muda_estado(self):
        professor = self.login("200001")
        resposta = professor.post("/professor/aulas/1/iniciar")
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(self.consultar("SELECT COUNT(*) FROM salas_virtuais"), [(0,)])
