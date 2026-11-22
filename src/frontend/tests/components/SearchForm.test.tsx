import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("@/lib/api", () => ({
  fetchJobs: vi.fn(),
  fetchSuggestions: vi.fn(),
}));

import { fetchSuggestions } from "@/lib/api";
import { SearchForm } from "@/components/SearchForm";

const fetchSuggestionsMock = vi.mocked(fetchSuggestions);

type Props = Parameters<typeof SearchForm>[0];

function renderForm(props: Partial<Props> = {}) {
  const onSearch = vi.fn();
  const onSortChange = vi.fn();
  const utils = render(
    <SearchForm onSearch={onSearch} onSortChange={onSortChange} isLoading={false} {...props} />,
  );
  return {
    ...utils,
    onSearch: (props.onSearch as ReturnType<typeof vi.fn>) ?? onSearch,
    onSortChange: (props.onSortChange as ReturnType<typeof vi.fn>) ?? onSortChange,
    user: userEvent.setup(),
    campoBusca: () => screen.getByPlaceholderText("Buscar vaga, empresa ou tecnologia..."),
    botaoBuscar: () => screen.getByRole("button", { name: /buscar vagas|buscando/i }),
  };
}

describe("SearchForm", () => {
  beforeEach(() => {
    fetchSuggestionsMock.mockReset();
    fetchSuggestionsMock.mockResolvedValue([]);
  });

  describe("busca", () => {
    it("desabilita o botão de busca enquanto o termo estiver vazio", () => {
      const { botaoBuscar } = renderForm();

      expect(botaoBuscar()).toBeDisabled();
    });

    it("desabilita o botão de busca para termo só com espaços", async () => {
      const { user, campoBusca, botaoBuscar } = renderForm();

      await user.type(campoBusca(), "   ");

      expect(botaoBuscar()).toBeDisabled();
    });

    it("envia termo, salários e itens por página ao submeter", async () => {
      const { user, campoBusca, botaoBuscar, onSearch } = renderForm();

      await user.type(campoBusca(), "java");
      await user.type(screen.getByPlaceholderText("Ex: 3000"), "3000");
      await user.type(screen.getByPlaceholderText("Ex: 15000"), "15000");
      await user.click(botaoBuscar());

      expect(onSearch).toHaveBeenCalledWith({ q: "java", sm: "3000", sx: "15000", total: 5 });
    });

    it("não chama onSearch quando o formulário é submetido sem termo", () => {
      const { container, onSearch } = renderForm();

      fireEvent.submit(container.querySelector("form")!);

      expect(onSearch).not.toHaveBeenCalled();
    });

    it("mostra 'Buscando...' e desabilita o botão enquanto carrega", () => {
      renderForm({ isLoading: true });

      const botao = screen.getByRole("button", { name: "Buscando..." });
      expect(botao).toBeDisabled();
    });

    it("dispara nova busca ao trocar itens por página quando já existe termo", async () => {
      const { user, campoBusca, onSearch } = renderForm();

      await user.type(campoBusca(), "react");
      await user.selectOptions(screen.getByDisplayValue("5"), "30");

      expect(onSearch).toHaveBeenCalledWith({ q: "react", sm: "", sx: "", total: 30 });
    });

    it("não dispara busca ao trocar itens por página sem termo", async () => {
      const { user, onSearch } = renderForm();

      await user.selectOptions(screen.getByDisplayValue("5"), "10");

      expect(onSearch).not.toHaveBeenCalled();
    });

    it("oferece as opções de 5, 10, 30 e 50 itens por página", () => {
      renderForm();

      const opcoes = screen.getAllByRole("option").map((o) => o.textContent);
      expect(opcoes).toEqual(["5", "10", "30", "50"]);
    });
  });

  describe("campos", () => {
    it("exibe os rótulos dos campos", () => {
      renderForm();

      expect(screen.getByText("Salário Mínimo (R$)")).toBeInTheDocument();
      expect(screen.getByText("Salário Máximo (R$)")).toBeInTheDocument();
      expect(screen.getByText("Itens por pág.")).toBeInTheDocument();
    });

    it("os campos de salário são numéricos", () => {
      renderForm();

      expect(screen.getByPlaceholderText("Ex: 3000")).toHaveAttribute("type", "number");
      expect(screen.getByPlaceholderText("Ex: 15000")).toHaveAttribute("type", "number");
    });

    it("o campo de busca é obrigatório", () => {
      const { campoBusca } = renderForm();

      expect(campoBusca()).toBeRequired();
    });

    it("começa com 5 itens por página", () => {
      renderForm();

      expect(screen.getByRole("combobox")).toHaveValue("5");
    });

    it("envia o termo sem remover espaços (o trim é responsabilidade do backend)", async () => {
      const { user, campoBusca, botaoBuscar, onSearch } = renderForm();

      await user.type(campoBusca(), " java ");
      await user.click(botaoBuscar());

      expect(onSearch).toHaveBeenCalledWith({ q: " java ", sm: "", sx: "", total: 5 });
    });
  });

  describe("ordenação", () => {
    const opcoes = [
      ["Stack", "stack"],
      ["Nível", "nivel"],
      ["Modalidade", "modalidade"],
      ["Salário", "salario"],
      ["Localidade", "localizacao"],
    ] as const;

    it.each(opcoes)("o botão '%s' chama onSortChange com '%s'", async (rotulo, valor) => {
      const { user, onSortChange } = renderForm();

      await user.click(screen.getByRole("button", { name: rotulo }));

      expect(onSortChange).toHaveBeenCalledWith(valor);
    });

    it("os botões de ordenação não submetem o formulário", async () => {
      const { user, campoBusca, onSearch } = renderForm();

      await user.type(campoBusca(), "java");
      await user.click(screen.getByRole("button", { name: "Salário" }));

      expect(onSearch).not.toHaveBeenCalled();
    });

    it("destaca o botão da ordenação ativa", () => {
      renderForm({ currentSort: "salario", currentOrder: "asc" });

      expect(screen.getByRole("button", { name: "Salário" })).toHaveClass("bg-indigo-600");
      expect(screen.getByRole("button", { name: "Stack" })).not.toHaveClass("bg-indigo-600");
    });

    it("mostra a seta apenas no botão ativo", () => {
      renderForm({ currentSort: "stack", currentOrder: "asc" });

      expect(screen.getByRole("button", { name: "Stack" }).querySelector("svg")).not.toBeNull();
      expect(screen.getByRole("button", { name: "Nível" }).querySelector("svg")).toBeNull();
    });

    it("gira a seta quando a ordem é decrescente", () => {
      renderForm({ currentSort: "stack", currentOrder: "desc" });

      expect(screen.getByRole("button", { name: "Stack" }).querySelector("svg")).toHaveClass("rotate-180");
    });

    it("não gira a seta quando a ordem é crescente", () => {
      renderForm({ currentSort: "stack", currentOrder: "asc" });

      expect(screen.getByRole("button", { name: "Stack" }).querySelector("svg")).not.toHaveClass("rotate-180");
    });

    it("sem ordenação ativa nenhum botão fica destacado", () => {
      renderForm();

      for (const rotulo of ["Stack", "Nível", "Modalidade", "Salário", "Localidade"]) {
        const botao = screen.getByRole("button", { name: rotulo });
        expect(botao).not.toHaveClass("bg-indigo-600");
        expect(botao.querySelector("svg")).toBeNull();
      }
    });
  });

  describe("autocomplete", () => {
    it("não busca sugestões com menos de 2 caracteres", async () => {
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "j");
      await new Promise((r) => setTimeout(r, 400));

      expect(fetchSuggestionsMock).not.toHaveBeenCalled();
    });

    it("busca sugestões com debounce (uma chamada ao final da digitação)", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java"]);
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "java");

      await waitFor(() => expect(fetchSuggestionsMock).toHaveBeenCalledTimes(1));
      expect(fetchSuggestionsMock).toHaveBeenCalledWith("java");
    });

    it("exibe as sugestões retornadas", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "jav");

      expect(await screen.findByText("JavaScript")).toBeInTheDocument();
      expect(screen.getByText("Java")).toBeInTheDocument();
    });

    it("não exibe lista quando não há sugestões", async () => {
      fetchSuggestionsMock.mockResolvedValue([]);
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "xyz");
      await waitFor(() => expect(fetchSuggestionsMock).toHaveBeenCalled());

      expect(screen.queryByRole("listbox")).toBeNull();
      expect(screen.queryByRole("list")).toBeNull();
    });

    it("ao clicar numa sugestão preenche o campo e dispara a busca", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca, onSearch } = renderForm();

      await user.type(campoBusca(), "jav");
      await user.click(await screen.findByText("JavaScript"));

      expect(campoBusca()).toHaveValue("JavaScript");
      expect(onSearch).toHaveBeenCalledWith({ q: "JavaScript", sm: "", sx: "", total: 5 });
      expect(screen.queryByText("Java")).toBeNull();
    });

    it("permite navegar pelas sugestões com o teclado e selecionar com Enter", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca, onSearch } = renderForm();

      await user.type(campoBusca(), "jav");
      await screen.findByText("JavaScript");
      await user.keyboard("{ArrowDown}{ArrowDown}{Enter}");

      expect(onSearch).toHaveBeenCalledWith({ q: "JavaScript", sm: "", sx: "", total: 5 });
    });

    it("ArrowDown não passa da última sugestão", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca, onSearch } = renderForm();

      await user.type(campoBusca(), "jav");
      await screen.findByText("JavaScript");
      await user.keyboard("{ArrowDown}{ArrowDown}{ArrowDown}{ArrowDown}{Enter}");

      expect(onSearch).toHaveBeenCalledWith(expect.objectContaining({ q: "JavaScript" }));
    });

    it("ArrowUp não passa da primeira sugestão", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca, onSearch } = renderForm();

      await user.type(campoBusca(), "jav");
      await screen.findByText("JavaScript");
      await user.keyboard("{ArrowDown}{ArrowUp}{ArrowUp}{Enter}");

      expect(onSearch).toHaveBeenCalledWith(expect.objectContaining({ q: "Java" }));
    });

    it("Enter sem sugestão selecionada submete o termo digitado", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca, onSearch } = renderForm();

      await user.type(campoBusca(), "jav");
      await screen.findByText("JavaScript");
      await user.keyboard("{Enter}");

      expect(onSearch).toHaveBeenCalledTimes(1);
      expect(onSearch).toHaveBeenCalledWith({ q: "jav", sm: "", sx: "", total: 5 });
    });

    it("Escape fecha a lista de sugestões", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "jav");
      await screen.findByText("JavaScript");
      await user.keyboard("{Escape}");

      expect(screen.queryByText("JavaScript")).toBeNull();
    });

    it("clicar fora fecha a lista de sugestões", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "jav");
      await screen.findByText("JavaScript");
      fireEvent.mouseDown(document.body);

      await waitFor(() => expect(screen.queryByText("JavaScript")).toBeNull());
    });

    it("reabre as sugestões ao focar novamente no campo", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "jav");
      await screen.findByText("JavaScript");
      fireEvent.mouseDown(document.body);
      await waitFor(() => expect(screen.queryByText("JavaScript")).toBeNull());

      fireEvent.focus(campoBusca());

      expect(await screen.findByText("JavaScript")).toBeInTheDocument();
    });

    it("limpa as sugestões quando o termo fica com menos de 2 caracteres", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "jav");
      await screen.findByText("JavaScript");
      await user.clear(campoBusca());
      await user.type(campoBusca(), "j");

      await waitFor(() => expect(screen.queryByText("JavaScript")).toBeNull());
    });

    it("renderiza as sugestões como itens de lista", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "jav");
      await screen.findByText("JavaScript");

      expect(screen.getByRole("list")).toBeInTheDocument();
      expect(screen.getAllByRole("listitem").map((li) => li.textContent)).toEqual(["Java", "JavaScript"]);
    });

    it("destaca a sugestão sob o mouse", async () => {
      fetchSuggestionsMock.mockResolvedValue(["Java", "JavaScript"]);
      const { user, campoBusca } = renderForm();

      await user.type(campoBusca(), "jav");
      await user.hover(await screen.findByText("JavaScript"));

      expect(screen.getByText("JavaScript")).toHaveClass("bg-indigo-50");
      expect(screen.getByText("Java")).not.toHaveClass("bg-indigo-50");
    });

  });
});
