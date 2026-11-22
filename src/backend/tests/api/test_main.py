"""Testes da aplicação FastAPI (main.py): health, middlewares e lifespan."""
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from tests.helpers import criar_vaga


class TestHealth:
    def test_health_retorna_200(self, client):
        resposta = client.get("/health")

        assert resposta.status_code == 200
        assert resposta.json() is True

    def test_health_nao_depende_do_elasticsearch(self, app):
        """Sem lifespan (sem Elasticsearch) o /health continua respondendo."""
        resposta = TestClient(app, base_url="http://localhost").get("/health")

        assert resposta.status_code == 200


class TestRotas:
    def test_registra_rota_de_busca(self, app):
        caminhos = {r.path for r in app.routes}

        assert "/api/vagas/buscar" in caminhos

    def test_rota_de_busca_aceita_apenas_get(self, client):
        assert client.post("/api/vagas/buscar", params={"q": "java"}).status_code == 405

    def test_rota_inexistente_retorna_404(self, client):
        assert client.get("/api/vagas/nao-existe").status_code == 404

    def test_documentacao_openapi_disponivel(self, client):
        resposta = client.get("/openapi.json")

        assert resposta.status_code == 200
        assert resposta.json()["info"]["title"] == "API Busca Vagas"


class TestTrustedHost:
    @pytest.mark.parametrize("host", ["http://localhost", "http://127.0.0.1"])
    def test_aceita_hosts_locais(self, app, host):
        assert TestClient(app, base_url=host).get("/health").status_code == 200

    def test_rejeita_host_desconhecido(self, app):
        resposta = TestClient(app, base_url="http://site-malicioso.com").get("/health")

        assert resposta.status_code == 400


class TestCors:
    def preflight(self, client, origem):
        return client.options(
            "/api/vagas/buscar",
            headers={"Origin": origem, "Access-Control-Request-Method": "GET"},
        )

    def test_permite_o_frontend_local(self, client):
        resposta = self.preflight(client, "http://localhost:3000")

        assert resposta.status_code == 200
        assert resposta.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert resposta.headers["access-control-allow-credentials"] == "true"

    def test_permite_a_origem_publica_montada_com_a_porta(self, client):
        """allow_origins usa PUBLIC_BASE_URL + ':' + PORT."""
        from config import settings

        origem = f"{settings.public_base_url}:{settings.port}"
        resposta = self.preflight(client, origem)

        assert resposta.headers.get("access-control-allow-origin") == origem

    def test_bloqueia_origem_desconhecida(self, client):
        resposta = self.preflight(client, "http://site-malicioso.com")

        assert "access-control-allow-origin" not in resposta.headers

    def test_requisicao_simples_do_frontend_recebe_header_cors(self, client):
        resposta = client.get("/health", headers={"Origin": "http://localhost:3000"})

        assert resposta.headers["access-control-allow-origin"] == "http://localhost:3000"


class TestGzip:
    def test_respostas_grandes_sao_comprimidas(self, client, servico_mock):
        servico_mock.pesquisar.return_value = ([criar_vaga(id=i) for i in range(50)], 50)

        resposta = client.get("/api/vagas/buscar", params={"q": "dev"}, headers={"Accept-Encoding": "gzip"})

        assert resposta.headers.get("content-encoding") == "gzip"

    def test_respostas_pequenas_nao_sao_comprimidas(self, client):
        resposta = client.get("/health", headers={"Accept-Encoding": "gzip"})

        assert "content-encoding" not in resposta.headers


class TestLifespan:
    @pytest.fixture
    def elastic_falso(self, monkeypatch):
        import main

        instancia = MagicMock(name="AsyncElasticsearch()")
        instancia.close = AsyncMock()
        classe = MagicMock(name="AsyncElasticsearch", return_value=instancia)
        monkeypatch.setattr(main, "AsyncElasticsearch", classe)
        return classe, instancia

    def test_cria_cliente_e_repositorio_no_startup(self, app, elastic_falso):
        from infrastructure.repositories.elastic_vaga_repository import ElasticVagaRepository

        classe, instancia = elastic_falso
        with TestClient(app, base_url="http://localhost"):
            assert app.state.elastic_client is instancia
            assert isinstance(app.state.vaga_repository, ElasticVagaRepository)

    def test_fecha_o_cliente_no_shutdown(self, app, elastic_falso):
        _, instancia = elastic_falso
        with TestClient(app, base_url="http://localhost"):
            instancia.close.assert_not_awaited()

        instancia.close.assert_awaited_once()

    def test_usa_url_configurada(self, app, elastic_falso, monkeypatch):
        import main

        monkeypatch.setattr(main.settings, "elastic_url", "http://es-teste:9200")
        classe, _ = elastic_falso
        with TestClient(app, base_url="http://localhost"):
            pass

        assert classe.call_args.kwargs["hosts"] == ["http://es-teste:9200"]

    def test_sem_usuario_nao_envia_basic_auth(self, app, elastic_falso, monkeypatch):
        import main

        monkeypatch.setattr(main.settings, "elastic_user", None)
        classe, _ = elastic_falso
        with TestClient(app, base_url="http://localhost"):
            pass

        assert classe.call_args.kwargs["basic_auth"] is None

    def test_com_usuario_envia_basic_auth(self, app, elastic_falso, monkeypatch):
        import main

        monkeypatch.setattr(main.settings, "elastic_user", "elastic")
        monkeypatch.setattr(main.settings, "elastic_password", "senha")
        classe, _ = elastic_falso
        with TestClient(app, base_url="http://localhost"):
            pass

        assert classe.call_args.kwargs["basic_auth"] == ("elastic", "senha")

    def test_busca_usa_o_repositorio_criado_no_startup(self, app, elastic_falso):
        _, instancia = elastic_falso
        instancia.search = AsyncMock(
            return_value={"hits": {"total": {"value": 0}, "hits": []}}
        )
        with TestClient(app, base_url="http://localhost") as c:
            resposta = c.get("/api/vagas/buscar", params={"q": "java"})

        assert resposta.status_code == 200
        instancia.search.assert_awaited_once()
