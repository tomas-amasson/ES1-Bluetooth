from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from flask import current_app


FUSO = ZoneInfo("America/Sao_Paulo")
DIAS = ("Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
        "Sexta-feira", "Sábado", "Domingo")


class RegraViolada(Exception):
    def __init__(self, mensagem, status=400):
        super().__init__(mensagem)
        self.status = status


def agora():
    return current_app.config["CLOCK"]().astimezone(FUSO)


def relogio():
    return datetime.now(FUSO)


def data_br(valor):
    return date.fromisoformat(valor).strftime("%d/%m/%Y")


def dia_semana(valor):
    return DIAS[date.fromisoformat(valor).weekday()]


def instante_br(valor):
    if valor:
        return datetime.fromisoformat(valor).astimezone(FUSO).strftime("%d/%m/%Y às %H:%M:%S")
    return "—"


def data_hora(dia, horario):
    return datetime.combine(date.fromisoformat(dia), time.fromisoformat(horario), FUSO)
