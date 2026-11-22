"""Funções auxiliares dos testes do backend."""
import inspect
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent.parent
DATASET = REPO_DIR / "dataset" / "vagas.txt"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from domain.entities.vaga import Vaga  # noqa: E402


def criar_vaga(**parcial) -> Vaga:
    dados = dict(
        id=47,
        empresa="TechNova",
        nome="Desenvolvedor Backend",
        stack="Java",
        localizacao_cidade="São Paulo",
        localizacao_estado="SP",
        nivel="junior",
        modalidade="remoto",
        salario=4500,
    )
    dados.update(parcial)
    return Vaga(**dados)


def argumentos_chamada(funcao, chamada) -> dict:
    """Associa args/kwargs de uma chamada de mock aos nomes dos parâmetros de `funcao`.

    Permite verificar os valores enviados sem depender de a chamada ser posicional ou nomeada.
    """
    assinatura = inspect.signature(funcao)
    parametros = list(assinatura.parameters)
    args = chamada.args
    if parametros and parametros[0] == "self":
        args = (None, *args)
    ligados = assinatura.bind(*args, **chamada.kwargs)
    ligados.apply_defaults()
    resultado = dict(ligados.arguments)
    resultado.pop("self", None)
    return resultado


def corpo_busca(resposta):
    """Extrai {vagas, total} da resposta de /api/vagas/buscar.

    A rota declara response_model=List[VagaResponse], então o corpo é uma lista com 1 item.
    """
    dados = resposta.json()
    assert isinstance(dados, list) and len(dados) == 1
    return dados[0]
