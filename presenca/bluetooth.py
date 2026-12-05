class BluetoothService:
    """Adaptador do protótipo. Os estados simulados ficam na mesma transação da sala."""

    def __init__(self, db):
        self.db = db

    def esta_disponivel(self, confirmado_no_simulador):
        return confirmado_no_simulador

    def iniciar_emissao(self, sala):
        self.db.execute(
            "UPDATE salas_virtuais SET emissao_simulada = 1 WHERE aula_id = ?",
            (sala.aula_id,),
        )

    def parar_emissao(self, sala):
        self.db.execute(
            "UPDATE salas_virtuais SET emissao_simulada = 0 WHERE aula_id = ?",
            (sala.aula_id,),
        )

    def iniciar_resposta(self, sessao):
        self.db.execute(
            """UPDATE sessoes_presenca SET resposta_simulada = 1
               WHERE aula_id = ? AND aluno_ra = ?""",
            (sessao.aula_id, sessao.aluno_ra),
        )
