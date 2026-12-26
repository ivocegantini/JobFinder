# JobFinder

Sistema de busca de vagas de tecnologia: em um único campo, a pessoa combina cargo, empresa, stack, cidade, nível e modalidade, e recebe uma lista ordenável e paginada.

## O problema

Quem procura vaga raramente pensa em um critério só. A busca real é algo como "Python, pleno, remoto, em São Paulo". Em uma lista comum, isso significa preencher vários filtros ou abrir vaga por vaga para descartar as que não servem.

O JobFinder resolve isso com **busca combinada em texto livre**. Ao digitar `python pleno remoto`, cada palavra é procurada em todos os campos da vaga, e só aparecem as vagas que atendem a **todas** elas. Os cartões de resultado já mostram salário, local, nível, modalidade e stack, o que facilita a comparação.

## O que ele faz

- **Busca por vários termos** em cargo, empresa, stack, cidade, estado, nível e modalidade, com correspondência parcial e sem diferenciar maiúsculas de minúsculas.
- **Ordenação** por stack, nível, modalidade, salário ou localidade, crescente ou decrescente.
- **Paginação** com 5, 10, 30 ou 50 vagas por página.
- **Faixa salarial** e **autocomplete**: presentes na interface, mas ainda incompletos (veja [Limitações conhecidas](#limitações-conhecidas)).

As vagas vêm de um arquivo de exemplo, [dataset/vagas.txt](dataset/vagas.txt). O projeto não coleta vagas de sites externos.

## Como funciona

```text
Next.js (interface)  →  FastAPI (API)  →  Elasticsearch (índice "vagas")
                                                   ↑
                              inicializa_elastic.py + dataset/vagas.txt
```

| Parte | Tecnologias | Pasta |
|---|---|---|
| Interface | Next.js, React, TypeScript, Tailwind CSS | [src/frontend](src/frontend) |
| API | Python, FastAPI | [src/backend](src/backend) |
| Busca | Elasticsearch e Kibana, via Docker Compose | [src/infra](src/infra) |

O backend separa domínio, aplicação e infraestrutura: a regra de busca depende de um contrato de repositório, e o Elasticsearch é uma implementação dele.

## Como executar

Pré-requisitos: Docker, Python 3 e Node.js. Antes de começar, leia as [limitações conhecidas](#limitações-conhecidas): duas delas afetam a instalação.

**1. Configuração e Elasticsearch**, a partir da raiz do repositório:

```bash
cp src/backend/.env.exemplo src/backend/.env
cp src/frontend/.env.exemplo src/frontend/.env
# Ajuste as senhas em src/backend/.env
docker compose --env-file src/backend/.env -f src/infra/Elasticsearch.yaml up -d elasticsearch
```

O Kibana é opcional e exige definir a senha do usuário `kibana_system` e a variável `KIBANA_PASSWORD`.

**2. Backend:**

```bash
cd src/backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python inicializa_elastic.py     # cria o índice e importa as vagas; execute uma única vez
uvicorn main:app --port 8000
```

Repetir a importação duplica as vagas no índice.

**3. Frontend**, em outro terminal:

```bash
cd src/frontend
npm install
npm run dev
```

A interface fica em <http://localhost:3000> e a documentação interativa da API em <http://localhost:8000/docs>.

## API

`GET /api/vagas/buscar`

| Parâmetro | Descrição |
|---|---|
| `q` | Termos de busca, com no mínimo 2 caracteres (obrigatório) |
| `sm`, `sx` | Salário mínimo e máximo |
| `page` | Número da página (padrão: 1) |
| `total` | Resultados por página, de 1 a 100 (padrão: 20) |
| `sort` | `stack`, `nivel`, `modalidade`, `salario` ou `localizacao` |
| `order` | `asc` (padrão) ou `desc` |

```bash
curl "http://localhost:8000/api/vagas/buscar?q=python+pleno+remoto&sort=salario&order=desc"
```

## Limitações conhecidas

- **O frontend não funciona a partir de um clone limpo.** Falta `src/frontend/lib/api.ts`, que faz as chamadas à API; a regra `lib/` do `.gitignore` impede que ele seja versionado.
- **A importação só funciona no Windows.** Em Linux e macOS, troque o caminho no fim de [inicializa_elastic.py](src/backend/inicializa_elastic.py) por `../../dataset/vagas.txt`.
- **O filtro de salário falha.** Informar `sm` ou `sx` causa erro na API.
- **O autocomplete não tem endpoint próprio** no backend.

## Testes

Veja as instruções do [backend](src/backend/tests/README.md) e do [frontend](src/frontend/tests/README.md).
