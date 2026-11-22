# Testes do frontend

Vitest + Testing Library (jsdom). Os testes descrevem o comportamento **atual** dos componentes
existentes (`app/page.tsx`, `components/JobCard.tsx`, `components/SearchForm.tsx`).

```bash
cd src/frontend
npm install
npm test               # roda uma vez
npm run test:watch     # modo watch
npm run test:coverage  # com cobertura (relatório em src/frontend/coverage/)
```

No VS Code: configuração **"Frontend: testes com cobertura (vitest)"** do `launch.json`.

## Observação sobre `lib/api.ts`

`app/page.tsx` e `components/SearchForm.tsx` importam `@/lib/api`, mas o arquivo não está no
repositório: a regra `lib/` do `.gitignore` (template Python) o ignora. Enquanto ele não existir,
`tests/vitest.config.mts` resolve `@/lib/api` para `tests/stubs/lib-api-ausente.ts`. Os testes de
componentes usam `vi.mock("@/lib/api")`, então não dependem do arquivo real.

Não há testes para `lib/api.ts` porque o arquivo não existe. Ao versioná-lo (ajuste o `.gitignore`
para não ignorar `src/frontend/lib/`), crie `tests/lib/api.test.ts` com os testes de `fetchJobs` e
`fetchSuggestions`.
