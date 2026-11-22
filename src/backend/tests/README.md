# Testes do backend

Testes do comportamento **atual** do código. Só cobrem funções/rotas que existem hoje.

## Preparar o ambiente (uma vez)

```bash
cd src/backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r tests/requirements-test.txt
```

## Rodar com cobertura

```bash
cd src/backend
python -m pytest -c tests/pytest.ini --rootdir=tests tests \
  --cov=. --cov-config=tests/.coveragerc --cov-report=term-missing --cov-report=html
```

Ou, no VS Code, use a configuração **"Backend: testes com cobertura (pytest)"** do `launch.json`.
O relatório HTML fica em `src/backend/tests/htmlcov/`.

## Estrutura

- `unit/`: entidade, serviço, repositório Elasticsearch (cliente mockado), config, middleware de log e script de carga
- `api/`: rotas HTTP e `main.py` (CORS, TrustedHost, GZip, lifespan) via `TestClient`, sem Elasticsearch real
- `unit/test_vaga_repository_contrato.py`: contrato abstrato `VagaRepository`

## Bugs conhecidos (testes marcados com `xfail(strict=True)`)

Esses testes descrevem o comportamento correto de funções existentes que hoje têm bug. Quando o bug
for corrigido, o teste passa a dar `XPASS` e a suíte falha, lembrando de remover o `xfail`.

- `infrastructure/repositories/elastic_vaga_repository.py`: filtro de salário usa `query["bool"]`
  em vez de `query["query"]["bool"]` → `KeyError` sempre que `sm`/`sx` são informados
- `api/middleware/log.py`: `from time import time` + `time.perf_counter()` → `AttributeError`
  (o middleware também não está registrado no `main.py`)
- `inicializa_elastic.py`: caminho fixo `..\\..\\dataset\\vagas.txt` só funciona no Windows
