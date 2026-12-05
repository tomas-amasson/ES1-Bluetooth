from dataclasses import dataclass

from werkzeug.security import check_password_hash, generate_password_hash


@dataclass(frozen=True)
class UsuarioComLogin:
    ra: str
    nome: str
    email: str
    perfil: str


class UsuarioDAO:
    def __init__(self, db):
        self.db = db

    def buscar_por_ra(self, ra):
        return self.db.execute(
            """SELECT ra, nome, email, perfil, senha_hash
               FROM base_institucional WHERE ra = ? AND ativo = 1""",
            (ra,),
        ).fetchone()

    def usuario_vinculado(self, ra):
        linha = self.db.execute(
            """SELECT b.ra, b.nome, b.email, b.perfil
               FROM usuarios u JOIN base_institucional b ON b.ra = u.ra
               WHERE u.ra = ? AND b.ativo = 1""",
            (ra,),
        ).fetchone()
        return UsuarioComLogin(**linha) if linha else None

    def vincular(self, ra, instante):
        self.db.execute(
            "INSERT OR IGNORE INTO usuarios (ra, vinculado_em) VALUES (?, ?)",
            (ra, instante),
        )

    def tentativas(self, ra):
        return self.db.execute(
            "SELECT falhas, bloqueado_ate FROM tentativas_login WHERE ra = ?", (ra,)
        ).fetchone()

    def registrar_falha(self, ra, falhas, bloqueado_ate):
        self.db.execute(
            """INSERT INTO tentativas_login VALUES (?, ?, ?)
               ON CONFLICT(ra) DO UPDATE SET falhas = excluded.falhas,
                   bloqueado_ate = excluded.bloqueado_ate""",
            (ra, falhas, bloqueado_ate),
        )

    def limpar_tentativas(self, ra):
        self.db.execute("DELETE FROM tentativas_login WHERE ra = ?", (ra,))


class UsuarioModel:
    # O custo de conferir uma senha também é aplicado a RAs inexistentes.
    HASH_FICTICIO = generate_password_hash("conta-inexistente", method="pbkdf2:sha256")

    def __init__(self, dao):
        self.dao = dao

    def validar_senha(self, ra, senha):
        registro = self.dao.buscar_por_ra(ra)
        senha_hash = registro["senha_hash"] if registro else self.HASH_FICTICIO
        confere = check_password_hash(senha_hash, senha)
        return registro is not None and confere
