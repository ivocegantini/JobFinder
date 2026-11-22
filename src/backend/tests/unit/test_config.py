"""Testes das configurações (config.Settings)."""
import pytest

from config import Settings

VARIAVEIS = [
    "ENV",
    "PUBLIC_BASE_URL",
    "HOST",
    "PORT",
    "SECRET_KEY",
    "ELASTIC_URL",
    "ELASTIC_USER",
    "ELASTIC_PASSWORD",
]


@pytest.fixture(autouse=True)
def ambiente_limpo(monkeypatch):
    for nome in VARIAVEIS:
        monkeypatch.delenv(nome, raising=False)


def criar(**kwargs) -> Settings:
    return Settings(_env_file=None, **kwargs)


def test_valores_padrao():
    s = criar()

    assert s.elastic_url == "http://localhost:9200"
    assert s.env == "dev"
    assert s.host == "127.0.0.1"
    assert s.port == 8000
    assert s.public_base_url == "http://localhost:8000"


def test_le_variaveis_de_ambiente(monkeypatch):
    monkeypatch.setenv("ELASTIC_URL", "http://es:9200")
    monkeypatch.setenv("ELASTIC_USER", "elastic")
    monkeypatch.setenv("ELASTIC_PASSWORD", "segredo")
    monkeypatch.setenv("PORT", "9000")

    s = criar()

    assert s.elastic_url == "http://es:9200"
    assert s.elastic_user == "elastic"
    assert s.elastic_password == "segredo"
    assert s.port == 9000


def test_porta_e_convertida_para_inteiro(monkeypatch):
    monkeypatch.setenv("PORT", "8080")

    assert isinstance(criar().port, int)


@pytest.mark.parametrize("env", ["prod", "PROD", "Prod"])
def test_is_prod_verdadeiro_em_producao(env):
    s = criar(env=env)

    assert s.is_prod is True
    assert s.cookie_secure is True


@pytest.mark.parametrize("env", ["dev", "hml", "test"])
def test_is_prod_falso_fora_de_producao(env):
    s = criar(env=env)

    assert s.is_prod is False
    assert s.cookie_secure is False


def test_ignora_variaveis_extras_do_env(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_text("ENV=prod\nDB_HOST=localhost\nCAMPO_QUALQUER=1\n", encoding="utf-8")

    s = Settings(_env_file=str(arquivo))

    assert s.is_prod is True


def test_secret_key_tem_valor_padrao():
    assert criar().secret_key == "your-secret-key"


def test_credenciais_do_elastic_sao_opcionais():
    s = criar()

    assert s.elastic_user is None
    assert s.elastic_password is None


def test_valores_explicitos_tem_prioridade():
    s = criar(elastic_url="http://outro:9200", port=7000, host="0.0.0.0")

    assert s.elastic_url == "http://outro:9200"
    assert s.port == 7000
    assert s.host == "0.0.0.0"


def test_instancia_global_settings_existe():
    import config

    assert isinstance(config.settings, Settings)
