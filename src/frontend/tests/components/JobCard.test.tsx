import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { JobCard } from "@/components/JobCard";
import { criarVaga } from "../fixtures";

describe("JobCard", () => {
  it("renderiza o nome da vaga como título", () => {
    render(<JobCard job={criarVaga({ nome: "Engenheiro de Dados" })} />);

    expect(screen.getByRole("heading", { name: "Engenheiro de Dados" })).toBeInTheDocument();
  });

  it("renderiza o nome da empresa", () => {
    render(<JobCard job={criarVaga({ empresa: "DataMinds" })} />);

    expect(screen.getByText("DataMinds")).toBeInTheDocument();
  });

  it("mostra as iniciais da empresa em maiúsculas como logo", () => {
    render(<JobCard job={criarVaga({ empresa: "codeRio" })} />);

    expect(screen.getByText("CO")).toBeInTheDocument();
  });

  it("funciona com empresas de nome com uma única letra", () => {
    render(<JobCard job={criarVaga({ empresa: "X" })} />);

    expect(screen.getAllByText("X").length).toBeGreaterThanOrEqual(1);
  });

  it("mostra cidade e estado", () => {
    render(<JobCard job={criarVaga({ localizacao_cidade: "Rio de Janeiro", localizacao_estado: "RJ" })} />);

    expect(screen.getByText(/Rio de Janeiro, RJ/)).toBeInTheDocument();
  });

  it("mostra modalidade, nível e stack", () => {
    render(<JobCard job={criarVaga({ modalidade: "presencial", nivel: "pleno", stack: "Python" })} />);

    expect(screen.getByText("presencial")).toBeInTheDocument();
    expect(screen.getByText("pleno")).toBeInTheDocument();
    expect(screen.getByText("Python")).toBeInTheDocument();
  });

  it("formata o salário no padrão brasileiro", () => {
    render(<JobCard job={criarVaga({ salario: 14500 })} />);

    expect(screen.getByText("R$ 14.500")).toBeInTheDocument();
  });

  it("renderiza a vaga como um <article>", () => {
    render(<JobCard job={criarVaga()} />);

    expect(screen.getByRole("article")).toBeInTheDocument();
  });

  it("exibe modalidade e nível exatamente como vêm da API", () => {
    render(<JobCard job={criarVaga({ modalidade: "hibrido", nivel: "senior" })} />);

    expect(screen.getByText("hibrido")).toHaveClass("capitalize");
    expect(screen.getByText("senior")).toHaveClass("capitalize");
  });

  it("usa apenas as duas primeiras letras da empresa nas iniciais", () => {
    render(<JobCard job={criarVaga({ empresa: "datatech" })} />);

    expect(screen.getByText("DA")).toBeInTheDocument();
  });

  it("formata salários grandes com separador de milhar", () => {
    render(<JobCard job={criarVaga({ salario: 1250000 })} />);

    expect(screen.getByText("R$ 1.250.000")).toBeInTheDocument();
  });
});
