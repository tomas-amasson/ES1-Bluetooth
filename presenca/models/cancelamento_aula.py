from presenca.bluetooth import BluetoothService
from presenca.db import transacao
from presenca.models.aula import AulaDAO, EstadoAula
from presenca.models.aula_ao_vivo import AulaAoVivoDAO
from presenca.models.edicao_aula import EdicaoAulaDAO


class CancelamentoAula:
    def __init__(self, db):
        self.db = db
        self.aulas = AulaDAO(db)
        self.edicoes = EdicaoAulaDAO(db)
        self.salas = AulaAoVivoDAO(db)
        self.bluetooth = BluetoothService(db)

    def cancelar(self, aula_id, quando):
        sala = self.salas.consultar(aula_id)
        if sala and sala.esta_aberta():
            self.salas.fechar(sala, quando)
            self.bluetooth.parar_emissao(sala)
        self.aulas.atualizar_estado(aula_id, EstadoAula.CANCELADA)
        self.edicoes.notificar_inscritos(aula_id, quando.isoformat())

    def cancelar_de_turmas_inativas(self, quando):
        for aula in self.edicoes.de_turmas_inativas():
            self.cancelar(aula["id"], quando)

    def cancelar_expiradas(self, quando):
        if self.edicoes.expiradas(quando):
            with transacao(self.db):
                for aula in self.edicoes.expiradas(quando):
                    self.cancelar(aula["id"], quando)
