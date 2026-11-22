"""Testes do middleware de log (api/middleware/log.py).

Obs.: o módulo faz `from time import time` e depois chama `time.perf_counter()`, o que gera
AttributeError em toda requisição. Os testes do comportamento pretendido ficam marcados como
xfail até o import ser corrigido para `import time`.
"""
import importlib
import logging

import pytest
from fastapi.testclient import TestClient

BUG_PERF_COUNTER = pytest.mark.xfail(
    raises=AttributeError,
    strict=True,
    reason="BUG em api/middleware/log.py: 'from time import time' + 'time.perf_counter()'",
)


@pytest.fixture
def modulo_log():
    import api.middleware.log as log

    log = importlib.reload(log)

    @log.app.get("/ping")
    async def ping():
        return {"ok": True}

    return log


@pytest.fixture
def client(modulo_log):
    return TestClient(modulo_log.app)


def test_publica_rotas_de_health(modulo_log):
    assert modulo_log.PUBLIC_PATHS == {"/health", "/health/detailed"}


def test_usa_o_logger_api(modulo_log):
    assert modulo_log.logger.name == "api"


def test_registra_a_funcao_log_como_middleware_http(modulo_log):
    middlewares = [m for m in modulo_log.app.user_middleware if m.kwargs.get("dispatch") is modulo_log.log]

    assert len(middlewares) == 1


def test_registra_log_de_entrada_antes_de_chamar_a_rota(modulo_log, caplog):
    cliente = TestClient(modulo_log.app, raise_server_exceptions=False)

    with caplog.at_level(logging.INFO, logger="api"):
        cliente.get("/ping")

    mensagens = [r.getMessage() for r in caplog.records if r.name == "api"]
    assert "→ GET /ping" in mensagens


@BUG_PERF_COUNTER
def test_adiciona_header_de_tempo_de_processamento(client):
    resposta = client.get("/ping")

    assert resposta.status_code == 200
    assert float(resposta.headers["x-process-time"]) >= 0


@BUG_PERF_COUNTER
def test_nao_altera_o_corpo_da_resposta(client):
    assert client.get("/ping").json() == {"ok": True}


@BUG_PERF_COUNTER
def test_registra_log_de_saida(client, caplog):
    with caplog.at_level(logging.INFO, logger="api"):
        client.get("/ping")

    mensagens = [r.getMessage() for r in caplog.records if r.name == "api"]
    assert any(m.startswith("← 200 /ping") for m in mensagens)
