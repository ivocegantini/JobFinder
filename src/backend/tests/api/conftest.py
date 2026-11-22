from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from application.services.vaga_service import VagaService
from tests.helpers import criar_vaga


@pytest.fixture
def app():
    import main

    yield main.app
    main.app.dependency_overrides.clear()


@pytest.fixture
def servico_mock():
    servico = MagicMock(spec=VagaService)
    servico.pesquisar = AsyncMock(return_value=([criar_vaga()], 1))
    return servico


@pytest.fixture
def client(app, servico_mock):
    """Cliente com o serviço mockado. O lifespan NÃO roda (sem Elasticsearch real).

    base_url usa 'localhost' por causa do TrustedHostMiddleware.
    """
    from api.dependencies import get_vagas_service

    app.dependency_overrides[get_vagas_service] = lambda: servico_mock
    return TestClient(app, base_url="http://localhost", raise_server_exceptions=False)


@pytest.fixture
def client_servico_real(app, repositorio_mock):
    """Cliente com o VagaService real e apenas o repositório mockado (teste de integração das camadas)."""
    from api.dependencies import get_vagas_service

    app.dependency_overrides[get_vagas_service] = lambda: VagaService(repository=repositorio_mock)
    return TestClient(app, base_url="http://localhost", raise_server_exceptions=False)
