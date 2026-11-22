import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { criarVaga } from "../fixtures";

vi.mock("@/lib/api", () => ({
  fetchJobs: vi.fn(),
  fetchSuggestions: vi.fn(),
}));

import { fetchJobs, fetchSuggestions } from "@/lib/api";
import Home from "@/app/page";

const fetchJobsMock = vi.mocked(fetchJobs);
const fetchSuggestionsMock = vi.mocked(fetchSuggestions);

const VAGAS = [
  criarVaga({ id: 1, nome: "Desenvolvedor Backend", empresa: "TechNova" }),
  criarVaga({ id: 2, nome: "Cientista de Dados", empresa: "DataMinds", stack: "Python" }),
];

function setup() {
  const user = userEvent.setup();
  render(<Home />);
  const campo = () => screen.getByPlaceholderText("Buscar vaga, empresa ou tecnologia...");
  const buscar = async (termo: string) => {
    await user.type(campo(), termo);
    await user.click(screen.getByRole("button", { name: "Buscar Vagas" }));
  };
  return { user, campo, buscar };
}

function ultimaChamada() {
  const chamadas = fetchJobsMock.mock.calls;
  return chamadas[chamadas.length - 1][0] as Record<string, unknown>;
}

describe("Home (app/page.tsx)", () => {
  beforeEach(() => {
    fetchJobsMock.mockReset();
    fetchSuggestionsMock.mockReset();
    fetchSuggestionsMock.mockResolvedValue([]);
    fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 2 });
  });

  describe("estado inicial", () => {
    it("renderiza o título da página", () => {
      setup();

      expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Encontre sua próxima oportunidade");
    });

    it("não chama a API antes do usuário pesquisar", () => {
      setup();

      expect(fetchJobsMock).not.toHaveBeenCalled();
    });

    it("mostra o estado vazio e o contador zerado antes da primeira busca", () => {
      setup();

      expect(screen.getByText("Nenhuma vaga encontrada")).toBeInTheDocument();
      expect(screen.getByText("0 vagas encontradas")).toBeInTheDocument();
    });

    it("não mostra paginação antes da primeira busca", () => {
      setup();

      expect(screen.queryByRole("button", { name: "Próxima" })).toBeNull();
      expect(screen.queryByRole("button", { name: "Anterior" })).toBeNull();
    });

    it("trocar itens por página antes de pesquisar não chama a API", async () => {
      const { user } = setup();

      await user.selectOptions(screen.getByDisplayValue("5"), "10");

      expect(fetchJobsMock).not.toHaveBeenCalled();
    });
  });

  describe("busca", () => {
    it("chama fetchJobs com os parâmetros padrão", async () => {
      const { buscar } = setup();

      await buscar("java");

      await waitFor(() => expect(fetchJobsMock).toHaveBeenCalledTimes(1));
      expect(ultimaChamada()).toEqual({
        q: "java",
        sm: undefined,
        sx: undefined,
        page: 1,
        total: 5,
        sort: undefined,
        order: "asc",
      });
    });

    it("converte salários para número", async () => {
      const { user, buscar } = setup();

      await user.type(screen.getByPlaceholderText("Ex: 3000"), "3000");
      await user.type(screen.getByPlaceholderText("Ex: 15000"), "9000");
      await buscar("java");

      await waitFor(() => expect(fetchJobsMock).toHaveBeenCalled());
      expect(ultimaChamada()).toMatchObject({ sm: 3000, sx: 9000 });
    });

    it("renderiza um card por vaga retornada", async () => {
      const { buscar } = setup();

      await buscar("dev");

      expect(await screen.findAllByRole("article")).toHaveLength(2);
      expect(screen.getByText("Cientista de Dados")).toBeInTheDocument();
    });

    it("mostra o total de vagas encontradas", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 42 });
      const { buscar } = setup();

      await buscar("dev");

      expect(await screen.findByText("42 vagas encontradas")).toBeInTheDocument();
    });

    it("mostra estado de carregamento enquanto aguarda a API", async () => {
      let resolver: (v: unknown) => void = () => {};
      fetchJobsMock.mockReturnValue(new Promise((r) => (resolver = r)) as never);
      const { buscar } = setup();

      await buscar("dev");

      expect(await screen.findByText("Buscando vagas...")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Buscando..." })).toBeDisabled();

      resolver({ vagas: VAGAS, total: 2 });
      expect(await screen.findByText("2 vagas encontradas")).toBeInTheDocument();
    });

    it("mostra estado vazio quando a busca não retorna vagas", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: [], total: 0 });
      const { buscar } = setup();

      await buscar("cobol");

      expect(await screen.findByText("Nenhuma vaga encontrada")).toBeInTheDocument();
    });

    it("tolera resposta sem campos vagas/total", async () => {
      fetchJobsMock.mockResolvedValue({} as never);
      const { buscar } = setup();

      await buscar("cobol");

      expect(await screen.findByText("0 vagas encontradas")).toBeInTheDocument();
    });

    it("mostra mensagem de erro quando a API falha", async () => {
      vi.spyOn(console, "error").mockImplementation(() => {});
      fetchJobsMock.mockRejectedValue(new Error("down"));
      const { buscar } = setup();

      await buscar("java");

      expect(
        await screen.findByText("Erro ao carregar as vagas. Verifique se a API está rodando."),
      ).toBeInTheDocument();
      expect(screen.queryByText("Nenhuma vaga encontrada")).toBeNull();
    });

    it("registra o erro no console quando a API falha", async () => {
      const consoleError = vi.spyOn(console, "error").mockImplementation(() => {});
      const erro = new Error("down");
      fetchJobsMock.mockRejectedValue(erro);
      const { buscar } = setup();

      await buscar("java");

      await waitFor(() => expect(consoleError).toHaveBeenCalledWith(erro));
    });

    it("uma nova busca bem-sucedida remove a mensagem de erro anterior", async () => {
      vi.spyOn(console, "error").mockImplementation(() => {});
      fetchJobsMock.mockRejectedValueOnce(new Error("down"));
      const { user, campo, buscar } = setup();

      await buscar("java");
      await screen.findByText(/Erro ao carregar as vagas/);
      await user.clear(campo());
      await buscar("python");

      expect(await screen.findAllByRole("article")).toHaveLength(2);
      expect(screen.queryByText(/Erro ao carregar as vagas/)).toBeNull();
    });
  });

  describe("paginação", () => {
    it("não mostra paginação quando há só uma página", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 2 });
      const { buscar } = setup();

      await buscar("dev");
      await screen.findAllByRole("article");

      expect(screen.queryByRole("button", { name: "Próxima" })).toBeNull();
    });

    it("mostra 'Página 1 de N' calculado com base nos itens por página", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 12 });
      const { buscar } = setup();

      await buscar("dev");

      expect(await screen.findByText("Página 1 de 3")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Anterior" })).toBeDisabled();
    });

    it("avança para a próxima página e busca novamente", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 12 });
      const { user, buscar } = setup();

      await buscar("dev");
      await user.click(await screen.findByRole("button", { name: "Próxima" }));

      await waitFor(() => expect(ultimaChamada()).toMatchObject({ page: 2 }));
      expect(await screen.findByText("Página 2 de 3")).toBeInTheDocument();
    });

    it("desabilita 'Próxima' na última página", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 10 });
      const { user, buscar } = setup();

      await buscar("dev");
      await user.click(await screen.findByRole("button", { name: "Próxima" }));

      expect(await screen.findByText("Página 2 de 2")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Próxima" })).toBeDisabled();
    });

    it("volta para a página anterior", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 12 });
      const { user, buscar } = setup();

      await buscar("dev");
      await user.click(await screen.findByRole("button", { name: "Próxima" }));
      await screen.findByText("Página 2 de 3");
      await user.click(screen.getByRole("button", { name: "Anterior" }));

      expect(await screen.findByText("Página 1 de 3")).toBeInTheDocument();
      expect(ultimaChamada()).toMatchObject({ page: 1 });
    });

    it("uma nova busca volta para a página 1", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 12 });
      const { user, campo, buscar } = setup();

      await buscar("dev");
      await user.click(await screen.findByRole("button", { name: "Próxima" }));
      await screen.findByText("Página 2 de 3");
      await user.clear(campo());
      await buscar("java");

      await waitFor(() => expect(ultimaChamada()).toMatchObject({ q: "java", page: 1 }));
    });

    it("trocar itens por página recalcula o total de páginas", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 30 });
      const { user, buscar } = setup();

      await buscar("dev");
      expect(await screen.findByText("Página 1 de 6")).toBeInTheDocument();

      await user.selectOptions(screen.getByDisplayValue("5"), "10");

      await waitFor(() => expect(ultimaChamada()).toMatchObject({ total: 10, page: 1 }));
      expect(await screen.findByText("Página 1 de 3")).toBeInTheDocument();
    });
  });

  describe("ordenação", () => {
    it("ordenar antes de pesquisar não chama a API", async () => {
      const { user } = setup();

      await user.click(screen.getByRole("button", { name: "Salário" }));

      expect(fetchJobsMock).not.toHaveBeenCalled();
    });

    it("escolher uma ordenação refaz a busca com sort e order=asc", async () => {
      const { user, buscar } = setup();

      await buscar("dev");
      await waitFor(() => expect(fetchJobsMock).toHaveBeenCalledTimes(1));
      await user.click(screen.getByRole("button", { name: "Salário" }));

      await waitFor(() => expect(ultimaChamada()).toMatchObject({ sort: "salario", order: "asc", page: 1 }));
    });

    it("clicar novamente na mesma ordenação inverte para desc", async () => {
      const { user, buscar } = setup();

      await buscar("dev");
      await user.click(screen.getByRole("button", { name: "Salário" }));
      await waitFor(() => expect(ultimaChamada()).toMatchObject({ sort: "salario", order: "asc" }));
      await user.click(screen.getByRole("button", { name: "Salário" }));

      await waitFor(() => expect(ultimaChamada()).toMatchObject({ sort: "salario", order: "desc" }));
    });

    it("trocar de critério reinicia a ordem para asc", async () => {
      const { user, buscar } = setup();

      await buscar("dev");
      await user.click(screen.getByRole("button", { name: "Salário" }));
      await user.click(screen.getByRole("button", { name: "Salário" }));
      await waitFor(() => expect(ultimaChamada()).toMatchObject({ order: "desc" }));
      await user.click(screen.getByRole("button", { name: "Nível" }));

      await waitFor(() => expect(ultimaChamada()).toMatchObject({ sort: "nivel", order: "asc" }));
    });

    it("ordenar volta para a página 1", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: VAGAS, total: 12 });
      const { user, buscar } = setup();

      await buscar("dev");
      await user.click(await screen.findByRole("button", { name: "Próxima" }));
      await waitFor(() => expect(ultimaChamada()).toMatchObject({ page: 2 }));
      await user.click(screen.getByRole("button", { name: "Stack" }));

      await waitFor(() => expect(ultimaChamada()).toMatchObject({ sort: "stack", page: 1 }));
    });

    it("destaca e gira a seta do critério ativo conforme a ordem", async () => {
      const { user, buscar } = setup();

      await buscar("dev");
      await user.click(screen.getByRole("button", { name: "Salário" }));

      const botao = screen.getByRole("button", { name: "Salário" });
      expect(botao).toHaveClass("bg-indigo-600");
      expect(botao.querySelector("svg")).not.toHaveClass("rotate-180");

      await user.click(botao);

      await waitFor(() => expect(botao.querySelector("svg")).toHaveClass("rotate-180"));
    });

    it("a ordenação é mantida em uma nova busca", async () => {
      const { user, campo, buscar } = setup();

      await buscar("dev");
      await user.click(screen.getByRole("button", { name: "Localidade" }));
      await waitFor(() => expect(ultimaChamada()).toMatchObject({ sort: "localizacao" }));
      await user.clear(campo());
      await buscar("java");

      await waitFor(() => expect(ultimaChamada()).toMatchObject({ q: "java", sort: "localizacao", order: "asc" }));
    });
  });

  describe("resultados", () => {
    it("cada card exibe os dados da vaga", async () => {
      fetchJobsMock.mockResolvedValue({ vagas: [VAGAS[1]], total: 1 });
      const { buscar } = setup();

      await buscar("dados");

      const card = await screen.findByRole("article");
      expect(within(card).getByText("Cientista de Dados")).toBeInTheDocument();
      expect(within(card).getByText("DataMinds")).toBeInTheDocument();
      expect(within(card).getByText("Python")).toBeInTheDocument();
    });
  });
});
