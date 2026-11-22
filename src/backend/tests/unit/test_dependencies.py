"""Testes da injeção de dependências da API."""
from types import SimpleNamespace

from api.dependencies import get_vagas_service
from application.services.vaga_service import VagaService


def requisicao_com_repositorio(repo):
    return SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(vaga_repository=repo)))


def test_cria_servico_com_o_repositorio_do_app_state(repositorio_mock):
    servico = get_vagas_service(requisicao_com_repositorio(repositorio_mock))

    assert isinstance(servico, VagaService)
    assert servico._repository is repositorio_mock


def test_cria_uma_nova_instancia_por_requisicao(repositorio_mock):
    requisicao = requisicao_com_repositorio(repositorio_mock)

    assert get_vagas_service(requisicao) is not get_vagas_service(requisicao)


async def test_servico_criado_usa_o_repositorio_do_app(repositorio_mock):
    servico = get_vagas_service(requisicao_com_repositorio(repositorio_mock))

    await servico.pesquisar("java")

    repositorio_mock.buscar.assert_awaited_once()
