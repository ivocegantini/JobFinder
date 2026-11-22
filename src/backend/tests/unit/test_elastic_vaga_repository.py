"""Testes da implementação do repositório sobre o Elasticsearch (cliente mockado)."""
from unittest.mock import AsyncMock, MagicMock

import pytest

from domain.entities.vaga import Vaga
from domain.repositories.vaga_repository import VagaRepository
from infrastructure.repositories.elastic_vaga_repository import ElasticVagaRepository

CAMPOS_BUSCA = {
    "nome",
    "empresa",
    "stack",
    "localizacao_cidade",
    "localizacao_estado",
    "nivel",
    "modalidade",
}

FONTE = {
    "id": 47,
    "nome": "Desenvolvedor Backend",
    "empresa": "TechNova",
    "stack": "Java",
    "localizacao_cidade": "São Paulo",
    "localizacao_estado": "SP",
    "nivel": "junior",
    "modalidade": "remoto",
    "salario": 4500,
}


def resposta_es(fontes=None, total=None):
    fontes = [FONTE] if fontes is None else fontes
    return {
        "hits": {
            "total": {"value": len(fontes) if total is None else total, "relation": "eq"},
            "hits": [{"_index": "vagas", "_id": str(i), "_source": f} for i, f in enumerate(fontes)],
        }
    }


@pytest.fixture
def cliente():
    c = MagicMock()
    c.search = AsyncMock(return_value=resposta_es())
    return c


@pytest.fixture
def repo(cliente):
    return ElasticVagaRepository(cliente)


def chamada(cliente) -> dict:
    return cliente.search.call_args.kwargs


def consulta(cliente) -> dict:
    """Corpo da busca, aceitando tanto body={...} quanto query=/sort= como kwargs."""
    kwargs = chamada(cliente)
    if "body" in kwargs:
        return kwargs["body"]
    return {"query": kwargs.get("query"), "sort": kwargs.get("sort", [])}


def clausulas_must(cliente) -> list:
    return consulta(cliente)["query"]["bool"]["must"]


def filtros(cliente) -> list:
    return consulta(cliente)["query"]["bool"].get("filter", [])


def ordenacao(cliente) -> list:
    return consulta(cliente).get("sort") or []


def deslocamento(cliente) -> int:
    kwargs = chamada(cliente)
    if "from_" in kwargs:
        return kwargs["from_"]
    return kwargs.get("from", consulta(cliente).get("from", 0))


def tamanho(cliente) -> int:
    kwargs = chamada(cliente)
    return kwargs.get("size", consulta(cliente).get("size"))


def test_implementa_o_contrato_do_dominio():
    assert issubclass(ElasticVagaRepository, VagaRepository)


class TestConsultaTextual:
    async def test_consulta_o_indice_vagas(self, repo, cliente):
        await repo.buscar("java")

        assert chamada(cliente)["index"] == "vagas"

    async def test_um_termo_gera_wildcard_em_todos_os_campos(self, repo, cliente):
        await repo.buscar("java")

        must = clausulas_must(cliente)
        assert len(must) == 1
        should = must[0]["bool"]["should"]
        assert must[0]["bool"]["minimum_should_match"] == 1
        campos = {next(iter(c["wildcard"])) for c in should}
        assert campos == CAMPOS_BUSCA
        for clausula in should:
            (config,) = clausula["wildcard"].values()
            assert config["value"] == "*java*"
            assert config["case_insensitive"] is True

    async def test_varios_termos_sao_combinados_com_and(self, repo, cliente):
        await repo.buscar("python são paulo")

        must = clausulas_must(cliente)
        assert len(must) == 3
        valores = [next(iter(m["bool"]["should"][0]["wildcard"].values()))["value"] for m in must]
        assert valores == ["*python*", "*são*", "*paulo*"]

    async def test_espacos_extras_sao_ignorados(self, repo, cliente):
        await repo.buscar("  java    spring  ")

        assert len(clausulas_must(cliente)) == 2

    async def test_termo_vazio_nao_gera_clausulas(self, repo, cliente):
        await repo.buscar("")

        assert clausulas_must(cliente) == []

    async def test_envia_a_consulta_no_body(self, repo, cliente):
        await repo.buscar("java")

        corpo = chamada(cliente)["body"]
        assert set(corpo) == {"query", "sort"}
        assert corpo["query"]["bool"]["filter"] == []


class TestOrdenacao:
    async def test_sem_ordenacao_usa_relevancia(self, repo, cliente):
        await repo.buscar("java")

        assert ordenacao(cliente) == []

    @pytest.mark.parametrize("campo", ["stack", "nivel", "modalidade", "salario"])
    @pytest.mark.parametrize("ordem", ["asc", "desc"])
    async def test_ordena_pelos_campos_permitidos(self, repo, cliente, campo, ordem):
        await repo.buscar("java", sort=campo, order=ordem)

        assert ordenacao(cliente)[0] == {campo: {"order": ordem}}

    async def test_localizacao_ordena_pela_cidade(self, repo, cliente):
        await repo.buscar("java", sort="localizacao", order="asc")

        assert ordenacao(cliente)[0] == {"localizacao_cidade": {"order": "asc"}}

    async def test_campo_de_ordenacao_desconhecido_e_ignorado(self, repo, cliente):
        await repo.buscar("java", sort="senha", order="asc")

        assert ordenacao(cliente) == []

    @pytest.mark.parametrize("ordem", [None, "", "xpto"])
    async def test_ordem_invalida_vira_asc(self, repo, cliente, ordem):
        await repo.buscar("java", sort="salario", order=ordem)

        assert ordenacao(cliente)[0] == {"salario": {"order": "asc"}}

    async def test_ordem_em_maiusculas_e_aceita_e_repassada_como_veio(self, repo, cliente):
        await repo.buscar("java", sort="salario", order="DESC")

        assert ordenacao(cliente)[0] == {"salario": {"order": "DESC"}}

    async def test_nome_interno_localizacao_cidade_nao_e_aceito_como_sort(self, repo, cliente):
        """Só o apelido 'localizacao' é aceito; o nome do campo no índice não está na lista."""
        await repo.buscar("java", sort="localizacao_cidade", order="asc")

        assert ordenacao(cliente) == []

    async def test_ordena_por_um_unico_campo(self, repo, cliente):
        await repo.buscar("java", sort="nivel", order="desc")

        assert len(ordenacao(cliente)) == 1


BUG_FILTRO_SALARIO = pytest.mark.xfail(
    raises=KeyError,
    strict=True,
    reason="BUG em elastic_vaga_repository.py: usa query['bool'] em vez de query['query']['bool'] ao montar o filtro de salário",
)


class TestFiltroDeSalario:
    async def test_sem_salario_nao_aplica_filtro(self, repo, cliente):
        await repo.buscar("java")

        assert filtros(cliente) == []

    @BUG_FILTRO_SALARIO
    async def test_salario_minimo_aplica_gte(self, repo, cliente):
        await repo.buscar("java", salario_minimo=5000)

        assert {"range": {"salario": {"gte": 5000}}} in filtros(cliente)

    @BUG_FILTRO_SALARIO
    async def test_salario_maximo_aplica_lte(self, repo, cliente):
        await repo.buscar("java", salario_maximo=9000)

        assert {"range": {"salario": {"lte": 9000}}} in filtros(cliente)

    @BUG_FILTRO_SALARIO
    async def test_faixa_salarial_completa(self, repo, cliente):
        await repo.buscar("java", salario_minimo=5000, salario_maximo=9000)

        assert {"range": {"salario": {"gte": 5000, "lte": 9000}}} in filtros(cliente)

    @BUG_FILTRO_SALARIO
    async def test_salario_zero_e_considerado(self, repo, cliente):
        await repo.buscar("java", salario_minimo=0)

        assert {"range": {"salario": {"gte": 0}}} in filtros(cliente)


class TestPaginacao:
    async def test_primeira_pagina(self, repo, cliente):
        await repo.buscar("java", page=1, total=20)

        assert tamanho(cliente) == 20
        assert deslocamento(cliente) == 0

    @pytest.mark.parametrize("pagina, por_pagina, esperado", [(2, 10, 10), (3, 5, 10), (5, 50, 200)])
    async def test_calcula_deslocamento(self, repo, cliente, pagina, por_pagina, esperado):
        await repo.buscar("java", page=pagina, total=por_pagina)

        assert tamanho(cliente) == por_pagina
        assert deslocamento(cliente) == esperado


class TestMapeamentoDoResultado:
    async def test_converte_hits_em_entidades(self, repo, cliente):
        vagas, total = await repo.buscar("java")

        assert total == 1
        assert vagas == [Vaga(**FONTE)]

    async def test_total_vem_do_total_de_hits_e_nao_da_pagina(self, repo, cliente):
        cliente.search.return_value = resposta_es([FONTE], total=73)

        vagas, total = await repo.buscar("java")

        assert len(vagas) == 1
        assert total == 73

    async def test_sem_resultados(self, repo, cliente):
        cliente.search.return_value = resposta_es([])

        assert await repo.buscar("cobol") == ([], 0)

    async def test_preserva_a_ordem_dos_hits(self, repo, cliente):
        fontes = [dict(FONTE, id=i, salario=1000 * i) for i in (3, 1, 2)]
        cliente.search.return_value = resposta_es(fontes)

        vagas, _ = await repo.buscar("java")

        assert [v.id for v in vagas] == [3, 1, 2]

    async def test_ignora_campos_extras_do_documento(self, repo, cliente):
        cliente.search.return_value = resposta_es([dict(FONTE, campo_extra="x")])

        vagas, _ = await repo.buscar("java")

        assert vagas == [Vaga(**FONTE)]

    async def test_propaga_erro_do_elasticsearch(self, repo, cliente):
        cliente.search.side_effect = ConnectionError("fora do ar")

        with pytest.raises(ConnectionError):
            await repo.buscar("java")
