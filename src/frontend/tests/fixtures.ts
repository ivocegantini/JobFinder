import type { ApiJob } from "@/types/job";

export function criarVaga(parcial: Partial<ApiJob> = {}): ApiJob {
  return {
    id: 47,
    empresa: "TechNova",
    nome: "Desenvolvedor Backend",
    stack: "Java",
    localizacao_cidade: "São Paulo",
    localizacao_estado: "SP",
    nivel: "junior",
    modalidade: "remoto",
    salario: 4500,
    ...parcial,
  };
}
