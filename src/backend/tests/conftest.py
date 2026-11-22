"""Fixtures compartilhadas dos testes do backend."""
from unittest.mock import AsyncMock, MagicMock

import pytest

from tests.helpers import criar_vaga
from domain.repositories.vaga_repository import VagaRepository


@pytest.fixture
def vaga():
    return criar_vaga()


@pytest.fixture
def repositorio_mock():
    """Repositório falso restrito ao contrato de VagaRepository (só existe `buscar`)."""
    repo = MagicMock(spec=VagaRepository)
    repo.buscar = AsyncMock(return_value=([criar_vaga()], 1))
    return repo
