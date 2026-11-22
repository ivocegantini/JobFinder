"""Testes do caso de uso de busca de vagas (VagaService)."""
import pytest  # pyright: ignore[reportMissingImports]

from application.services.vaga_service import VagaService
from domain.repositories.vaga_repository import VagaRepository
from tests.helpers import argumentos_chamada, criar_vaga


@pytest.fixture
def servico(repositorio_mock):
    return VagaService(repository=repositorio_mock)


def argumentos_busca(repositorio_mock) -> dict:
    return argumentos_chamada(VagaRepository.buscar, repositorio_mock.buscar.call_args)


class TestValidacaoDoTermo:
    @pytest.mark.parametrize("termo", [None, "", "   ", "\t\n"])
    async def test_termo_vazio_gera_erro(self, servico, repositorio_mock, termo):
        with pytest.raises(ValueError, match="não pode ser vazio"):
            await servico.pesquisar(termo)

        repositorio_mock.buscar.assert_not_called()

    @pytest.mark.parametrize("termo", ["a", " a ", "J"])
    async def test_termo_com_menos_de_2_caracteres_gera_erro(self, servico, repositorio_mock, termo):
        with pytest.raises(ValueError, match="ao menos 2 caracteres"):
            await servico.pesquisar(termo)

        repositorio_mock.buscar.assert_not_called()

    async def test_termo_com_2_caracteres_e_aceito(self, servico, repositorio_mock):
        await servico.pesquisar("go")

        repositorio_mock.buscar.assert_awaited_once()

    async def test_remove_espacos_do_termo_antes_de_buscar(self, servico, repositorio_mock):
        await servico.pesquisar("   java   ")

        assert argumentos_busca(repositorio_mock)["termo"] == "java"

    async def test_preserva_espacos_internos_do_termo(self, servico, repositorio_mock):
        await servico.pesquisar("  python   são paulo ")

        assert argumentos_busca(repositorio_mock)["termo"] == "python   são paulo"

    async def test_valida_o_tamanho_depois_de_remover_espacos(self, servico, repositorio_mock):
        """'  a  ' tem 5 caracteres, mas só 1 após o strip: deve ser rejeitado."""
        with pytest.raises(ValueError, match="ao menos 2 caracteres"):
            await servico.pesquisar("  a  ")


class TestRepasseDeParametros:
    async def test_usa_valores_padrao_de_paginacao(self, servico, repositorio_mock):
        await servico.pesquisar("java")

        args = argumentos_busca(repositorio_mock)
        assert args["page"] == 1
        assert args["total"] == 20
        assert args["salario_minimo"] is None
        assert args["salario_maximo"] is None
        assert args["sort"] is None
        assert args["order"] is None

    async def test_repassa_todos_os_parametros_ao_repositorio(self, servico, repositorio_mock):
        await servico.pesquisar(
            "react",
            salario_minimo=3000,
            salario_maximo=15000,
            page=3,
            total=10,
            sort="salario",
            order="desc",
        )

        assert argumentos_busca(repositorio_mock) == {
            "termo": "react",
            "salario_minimo": 3000,
            "salario_maximo": 15000,
            "page": 3,
            "total": 10,
            "sort": "salario",
            "order": "desc",
        }

    async def test_retorna_vagas_e_total_do_repositorio(self, servico, repositorio_mock):
        vagas = [criar_vaga(id=1), criar_vaga(id=2)]
        repositorio_mock.buscar.return_value = (vagas, 42)

        resultado = await servico.pesquisar("java")

        assert resultado == (vagas, 42)

    async def test_consulta_o_repositorio_uma_unica_vez(self, servico, repositorio_mock):
        await servico.pesquisar("java", page=2)

        repositorio_mock.buscar.assert_awaited_once()

    async def test_propaga_erros_do_repositorio(self, servico, repositorio_mock):
        repositorio_mock.buscar.side_effect = RuntimeError("elastic fora do ar")

        with pytest.raises(RuntimeError, match="elastic fora do ar"):
            await servico.pesquisar("java")
