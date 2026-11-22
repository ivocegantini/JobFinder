/**
 * Stub usado pelo tests/vitest.config.mts SOMENTE enquanto src/frontend/lib/api.ts não existir.
 * Qualquer chamada falha com mensagem explicativa.
 */
const MENSAGEM =
  "src/frontend/lib/api.ts não existe no repositório (ignorado pela regra 'lib/' do .gitignore)";

export function fetchJobs(..._args: unknown[]): never {
  throw new Error(MENSAGEM);
}

export function fetchSuggestions(..._args: unknown[]): never {
  throw new Error(MENSAGEM);
}
