"""Testes HTTP das rotas /api/vagas (serviço mockado ou serviço real com repositório mockado)."""
import pytest

from application.services.vaga_service import VagaService
from tests.helpers import argumentos_chamada, corpo_busca, criar_vaga

URL = "/api/vagas/buscar"


def argumentos_servico(servico_mock) -> dict:
    return argumentos_chamada(VagaService.pesquisar, servico_mock.pesquisar.call_args)


class TestContratoDaResposta:
    def test_retorna_200_com_vagas_e_total(self, client):
        resposta = client.get(URL, params={"q": "java"})

        assert resposta.status_code == 200
        corpo = corpo_busca(resposta)
        assert corpo["total"] == 1
        assert len(corpo["vagas"]) == 1

    def test_resposta_e_uma_lista_com_um_objeto_vagas_e_total(self, client):
        """A rota declara response_model=List[VagaResponse]."""
        dados = client.get(URL, params={"q": "java"}).json()

        assert isinstance(dados, list)
        assert len(dados) == 1
        assert set(dados[0]) == {"vagas", "total"}

    def test_serializa_todos_os_campos_da_vaga(self, client):
        vaga = corpo_busca(client.get(URL, params={"q": "java"}))["vagas"][0]

        assert vaga == {
            "id": 47,
            "empresa": "TechNova",
            "nome": "Desenvolvedor Backend",
            "stack": "Java",
            "localizacao_cidade": "São Paulo",
            "localizacao_estado": "SP",
            "nivel": "junior",
            "modalidade": "remoto",
            "salario": 4500,
        }

    def test_id_e_salario_sao_serializados_como_float(self, client):
        """VagaResponseItem declara id e salario como float."""
        vaga = corpo_busca(client.get(URL, params={"q": "java"}))["vagas"][0]

        assert isinstance(vaga["id"], float)
        assert isinstance(vaga["salario"], float)

    def test_preserva_a_ordem_das_vagas_do_servico(self, client, servico_mock):
        servico_mock.pesquisar.return_value = ([criar_vaga(id=i) for i in (3, 1, 2)], 3)

        vagas = corpo_busca(client.get(URL, params={"q": "dev"}))["vagas"]

        assert [v["id"] for v in vagas] == [3, 1, 2]

    def test_lista_vazia(self, client, servico_mock):
        servico_mock.pesquisar.return_value = ([], 0)

        assert corpo_busca(client.get(URL, params={"q": "cobol"})) == {"vagas": [], "total": 0}

    def test_total_pode_ser_maior_que_a_pagina(self, client, servico_mock):
        servico_mock.pesquisar.return_value = ([criar_vaga(id=i) for i in range(5)], 80)

        corpo = corpo_busca(client.get(URL, params={"q": "dev", "total": 5}))

        assert len(corpo["vagas"]) == 5
        assert corpo["total"] == 80


class TestRepasseDeParametros:
    def test_valores_padrao(self, client, servico_mock):
        client.get(URL, params={"q": "java"})

        args = argumentos_servico(servico_mock)
        assert args["termo"] == "java"
        assert args["page"] == 1
        assert args["total"] == 20
        assert args["salario_minimo"] is None
        assert args["salario_maximo"] is None

    def test_repassa_todos_os_parametros(self, client, servico_mock):
        client.get(
            URL,
            params={"q": "react", "sm": 3000, "sx": 15000, "page": 2, "total": 10, "sort": "salario", "order": "desc"},
        )

        args = argumentos_servico(servico_mock)
        assert args["termo"] == "react"
        assert args["salario_minimo"] == 3000
        assert args["salario_maximo"] == 15000
        assert args["page"] == 2
        assert args["total"] == 10
        assert args["sort"] == "salario"
        assert args["order"] == "desc"

    def test_aceita_salarios_decimais(self, client, servico_mock):
        client.get(URL, params={"q": "java", "sm": "3500.50", "sx": "9999.99"})

        args = argumentos_servico(servico_mock)
        assert args["salario_minimo"] == 3500.5
        assert args["salario_maximo"] == 9999.99

    def test_sort_e_order_sao_repassados_sem_validacao_na_rota(self, client, servico_mock):
        """A validação/normalização de sort e order é feita no repositório."""
        resposta = client.get(URL, params={"q": "java", "sort": "qualquer", "order": "aleatorio"})

        assert resposta.status_code == 200
        args = argumentos_servico(servico_mock)
        assert args["sort"] == "qualquer"
        assert args["order"] == "aleatorio"

    def test_ignora_parametros_desconhecidos(self, client, servico_mock):
        resposta = client.get(URL, params={"q": "java", "xpto": "1"})

        assert resposta.status_code == 200
        servico_mock.pesquisar.assert_awaited_once()


class TestValidacao:
    def test_sem_termo_retorna_erro_do_cliente(self, client_servico_real):
        resposta = client_servico_real.get(URL)

        assert resposta.status_code in (400, 422)

    def test_termo_curto_retorna_400(self, client_servico_real):
        resposta = client_servico_real.get(URL, params={"q": "a"})

        assert resposta.status_code == 400
        assert "2 caracteres" in resposta.json()["detail"]

    def test_termo_so_com_espacos_retorna_400(self, client_servico_real):
        resposta = client_servico_real.get(URL, params={"q": "   "})

        assert resposta.status_code == 400

    def test_value_error_do_servico_vira_400_com_mensagem(self, client, servico_mock):
        servico_mock.pesquisar.side_effect = ValueError("mensagem de validação")

        resposta = client.get(URL, params={"q": "java"})

        assert resposta.status_code == 400
        assert resposta.json() == {"detail": "mensagem de validação"}

    @pytest.mark.parametrize(
        "params",
        [
            {"page": 0},
            {"page": -1},
            {"total": 0},
            {"total": 101},
            {"sm": "abc"},
            {"sx": "abc"},
            {"page": "um"},
        ],
    )
    def test_parametros_invalidos_retornam_422(self, client, servico_mock, params):
        resposta = client.get(URL, params={"q": "java", **params})

        assert resposta.status_code == 422
        servico_mock.pesquisar.assert_not_called()

    def test_total_100_e_aceito(self, client):
        assert client.get(URL, params={"q": "java", "total": 100}).status_code == 200

    def test_termo_vazio_na_query_string_retorna_422(self, client, servico_mock):
        """Query(min_length=1) rejeita q= antes de chegar ao serviço."""
        resposta = client.get(URL, params={"q": ""})

        assert resposta.status_code == 422
        servico_mock.pesquisar.assert_not_called()


class TestErrosDeInfraestrutura:
    def test_erro_inesperado_nao_vaza_detalhes_internos(self, client, servico_mock):
        servico_mock.pesquisar.side_effect = RuntimeError("senha=123 stacktrace interno")

        resposta = client.get(URL, params={"q": "java"})

        assert resposta.status_code == 500
        assert "senha=123" not in resposta.text


class TestIntegracaoComServicoReal:
    def test_busca_completa_ate_o_repositorio(self, client_servico_real, repositorio_mock):
        repositorio_mock.buscar.return_value = ([criar_vaga(id=1), criar_vaga(id=2)], 2)

        resposta = client_servico_real.get(URL, params={"q": "  java  ", "sm": 4000})

        assert resposta.status_code == 200
        assert corpo_busca(resposta)["total"] == 2
        repositorio_mock.buscar.assert_awaited_once()
        assert repositorio_mock.buscar.call_args.args[0] == "java"
