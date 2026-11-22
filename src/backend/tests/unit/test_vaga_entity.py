"""Testes da entidade de domínio Vaga."""
import dataclasses
import typing

import pytest

from domain.entities.vaga import Vaga
from tests.helpers import criar_vaga

CAMPOS = [
    "id",
    "empresa",
    "nome",
    "stack",
    "localizacao_cidade",
    "localizacao_estado",
    "nivel",
    "modalidade",
    "salario",
]


def test_possui_todos_os_campos_do_dataset():
    assert [f.name for f in dataclasses.fields(Vaga)] == CAMPOS


def test_cria_vaga_com_os_valores_informados():
    vaga = criar_vaga(nome="Cientista de Dados", salario=18000)

    assert vaga.nome == "Cientista de Dados"
    assert vaga.salario == 18000
    assert vaga.empresa == "TechNova"


def test_e_imutavel():
    vaga = criar_vaga()

    with pytest.raises(dataclasses.FrozenInstanceError):
        vaga.salario = 1  # type: ignore[misc]


def test_vagas_com_mesmos_dados_sao_iguais_e_hashaveis():
    assert criar_vaga() == criar_vaga()
    assert len({criar_vaga(), criar_vaga()}) == 1


def test_vagas_com_ids_diferentes_sao_diferentes():
    assert criar_vaga(id=1) != criar_vaga(id=2)


def test_tipos_declarados_dos_campos():
    tipos = typing.get_type_hints(Vaga)

    assert tipos["id"] is float
    assert tipos["salario"] is float
    for campo in CAMPOS:
        if campo not in ("id", "salario"):
            assert tipos[campo] is str, campo


def test_exige_todos_os_campos():
    with pytest.raises(TypeError):
        Vaga(id=1, empresa="X")  # type: ignore[call-arg]


def test_aceita_campos_nomeados_em_qualquer_ordem():
    vaga = Vaga(
        salario=1000,
        modalidade="remoto",
        nivel="pleno",
        localizacao_estado="RJ",
        localizacao_cidade="Rio de Janeiro",
        stack="Go",
        nome="Dev Go",
        empresa="CodeRio",
        id=1,
    )

    assert vaga.empresa == "CodeRio"
    assert vaga.localizacao_estado == "RJ"
