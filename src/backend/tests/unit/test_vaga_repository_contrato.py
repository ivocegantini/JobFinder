"""Testes do contrato abstrato do repositório (domain/repositories/vaga_repository.py)."""
import inspect

import pytest

from domain.repositories.vaga_repository import VagaRepository


def test_nao_pode_ser_instanciado_diretamente():
    with pytest.raises(TypeError):
        VagaRepository()  # type: ignore[abstract]


def test_buscar_e_abstrato_e_assincrono():
    assert "buscar" in VagaRepository.__abstractmethods__
    assert inspect.iscoroutinefunction(VagaRepository.buscar)


def test_assinatura_de_buscar():
    parametros = inspect.signature(VagaRepository.buscar).parameters

    assert list(parametros) == ["self", "termo", "salario_minimo", "salario_maximo", "page", "total", "sort", "order"]
    assert parametros["page"].default == 1
    assert parametros["total"].default == 20
    for nome in ("termo", "salario_minimo", "salario_maximo", "sort", "order"):
        assert parametros[nome].default is None, nome


async def test_subclasse_concreta_pode_ser_usada():
    class RepositorioEmMemoria(VagaRepository):
        async def buscar(self, termo=None, salario_minimo=None, salario_maximo=None, page=1, total=20, sort=None, order=None):
            return [], 0

    assert await RepositorioEmMemoria().buscar("java") == ([], 0)
