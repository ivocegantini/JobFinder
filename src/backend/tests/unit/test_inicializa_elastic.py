"""Testes do script de carga inicial do Elasticsearch (inicializa_elastic.py).

O script executa tudo no import (conexão, criação de índice e carga). Os testes importam o
módulo com o cliente do Elasticsearch e o helpers.bulk mockados.
"""
import builtins
import csv
import importlib
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import config
from tests.helpers import BACKEND_DIR, DATASET


def linhas_dataset():
    with open(DATASET, encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.fixture
def importar(monkeypatch):
    """Importa o script em um ambiente controlado e devolve o que foi chamado."""

    def _importar(indice_existe=False, corrigir_caminho=True):
        monkeypatch.chdir(BACKEND_DIR)

        es = MagicMock(name="es")
        es.indices.exists.return_value = indice_existe
        classe_es = MagicMock(name="Elasticsearch", return_value=es)
        monkeypatch.setattr("elasticsearch.Elasticsearch", classe_es)

        acoes_enviadas = []

        def bulk_falso(cliente, acoes, **kwargs):
            acoes_enviadas.extend(list(acoes))
            return len(acoes_enviadas), []

        bulk = MagicMock(side_effect=bulk_falso)
        monkeypatch.setattr("elasticsearch.helpers.bulk", bulk)

        if corrigir_caminho:
            # Isola o problema do caminho fixo no estilo Windows ("..\\..\\dataset\\vagas.txt"),
            # testado separadamente em test_caminho_do_dataset_funciona_em_qualquer_so.
            open_real = builtins.open

            def open_redirecionado(arquivo, *args, **kwargs):
                if str(arquivo).replace("\\", "/").endswith("dataset/vagas.txt"):
                    arquivo = DATASET
                return open_real(arquivo, *args, **kwargs)

            monkeypatch.setattr(builtins, "open", open_redirecionado)

        sys.modules.pop("inicializa_elastic", None)
        modulo = importlib.import_module("inicializa_elastic")
        return SimpleNamespace(modulo=modulo, es=es, classe_es=classe_es, bulk=bulk, acoes=acoes_enviadas)

    yield _importar
    sys.modules.pop("inicializa_elastic", None)


@pytest.mark.xfail(
    sys.platform != "win32",
    raises=FileNotFoundError,
    strict=True,
    reason="BUG: caminho fixo '..\\..\\dataset\\vagas.txt' usa separador do Windows",
)
def test_caminho_do_dataset_funciona_em_qualquer_so(importar):
    resultado = importar(corrigir_caminho=False)

    assert len(resultado.acoes) == len(linhas_dataset())


def test_cria_indice_quando_nao_existe(importar):
    r = importar(indice_existe=False)

    r.es.indices.exists.assert_called_once_with(index="vagas")
    r.es.indices.create.assert_called_once()
    assert r.es.indices.create.call_args.kwargs["index"] == "vagas"


def test_cria_indice_com_o_mapping_definido(importar):
    r = importar(indice_existe=False)

    assert r.es.indices.create.call_args.kwargs["body"] is r.modulo.mapping


def test_nao_recria_indice_existente(importar):
    r = importar(indice_existe=True)

    r.es.indices.create.assert_not_called()


def test_mapping_usa_normalizer_sem_acento_nos_campos_textuais(importar):
    r = importar()

    mapping = r.modulo.mapping
    normalizer = mapping["settings"]["analysis"]["normalizer"]["fold_normalizer"]
    assert normalizer["filter"] == ["lowercase", "asciifolding"]
    props = mapping["mappings"]["properties"]
    for campo in ("nome", "empresa", "localizacao_cidade"):
        assert props[campo] == {"type": "keyword", "normalizer": "fold_normalizer"}


def test_mapping_define_tipos_numericos(importar):
    props = importar().modulo.mapping["mappings"]["properties"]

    assert props["id"]["type"] == "long"
    assert props["salario"]["type"] == "long"


def test_mapping_cobre_todos_os_campos_do_dataset(importar):
    props = importar().modulo.mapping["mappings"]["properties"]

    assert set(linhas_dataset()[0].keys()) == set(props)


def test_importa_todas_as_linhas_do_dataset(importar):
    r = importar()

    assert len(r.acoes) == len(linhas_dataset())
    r.bulk.assert_called_once()
    assert r.bulk.call_args.kwargs.get("raise_on_error") is False


def test_cada_acao_vai_para_o_indice_vagas_com_os_dados_da_linha(importar):
    r = importar()

    primeira = r.acoes[0]
    assert primeira["_index"] == "vagas"
    assert primeira["_source"] == linhas_dataset()[0]


def test_ids_do_dataset_sao_unicos():
    ids = [linha["id"] for linha in linhas_dataset()]

    assert len(ids) == len(set(ids))


def test_informa_quantidade_importada(importar, capsys):
    importar()

    saida = capsys.readouterr().out
    assert f"Importados: {len(linhas_dataset())} documentos. Erros: 0" in saida


def test_conecta_na_url_configurada(importar):
    r = importar()

    assert r.classe_es.call_args.kwargs["hosts"] == [config.settings.elastic_url]


def test_sem_usuario_envia_basic_auth_com_none(importar, monkeypatch):
    """Diferente do main.py, o script sempre envia a tupla (usuário, senha), mesmo vazia."""
    monkeypatch.setattr(config.settings, "elastic_user", None)
    monkeypatch.setattr(config.settings, "elastic_password", None)

    r = importar()

    assert r.classe_es.call_args.kwargs["basic_auth"] == (None, None)


def test_com_usuario_envia_basic_auth(importar, monkeypatch):
    monkeypatch.setattr(config.settings, "elastic_user", "elastic")
    monkeypatch.setattr(config.settings, "elastic_password", "senha")

    r = importar()

    assert r.classe_es.call_args.kwargs["basic_auth"] == ("elastic", "senha")


def test_nao_usa_normalizer_em_stack_estado_nivel_e_modalidade(importar):
    props = importar().modulo.mapping["mappings"]["properties"]

    for campo in ("stack", "localizacao_estado", "nivel", "modalidade"):
        assert props[campo] == {"type": "keyword"}, campo


class TestImportarCsv:
    """Chama importar_csv diretamente com um CSV temporário."""

    def test_envia_uma_acao_por_linha_para_o_indice_informado(self, importar, tmp_path, capsys):
        r = importar()
        r.acoes.clear()
        r.bulk.reset_mock()
        capsys.readouterr()
        arquivo = tmp_path / "mini.csv"
        arquivo.write_text("id,nome\n1,Dev A\n2,Dev B\n", encoding="utf-8")

        r.modulo.importar_csv(str(arquivo), "indice_teste")

        assert r.acoes == [
            {"_index": "indice_teste", "_source": {"id": "1", "nome": "Dev A"}},
            {"_index": "indice_teste", "_source": {"id": "2", "nome": "Dev B"}},
        ]
        assert r.bulk.call_args.args[0] is r.es
        assert "Importados: 2 documentos. Erros: 0" in capsys.readouterr().out

    def test_csv_so_com_cabecalho_nao_envia_documentos(self, importar, tmp_path):
        r = importar()
        r.acoes.clear()
        arquivo = tmp_path / "vazio.csv"
        arquivo.write_text("id,nome\n", encoding="utf-8")

        r.modulo.importar_csv(str(arquivo), "vagas")

        assert r.acoes == []

    def test_informa_quantidade_de_erros_do_bulk(self, importar, tmp_path, capsys, monkeypatch):
        r = importar()
        capsys.readouterr()
        monkeypatch.setattr(r.modulo.helpers, "bulk", lambda *a, **k: (1, [{"erro": 1}, {"erro": 2}]))
        arquivo = tmp_path / "mini.csv"
        arquivo.write_text("id\n1\n", encoding="utf-8")

        r.modulo.importar_csv(str(arquivo), "vagas")

        assert "Importados: 1 documentos. Erros: 2" in capsys.readouterr().out

    def test_arquivo_inexistente_gera_erro(self, importar, tmp_path):
        r = importar()

        with pytest.raises(FileNotFoundError):
            r.modulo.importar_csv(str(tmp_path / "nao-existe.csv"), "vagas")
