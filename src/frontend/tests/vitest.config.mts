import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";

const raiz = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

/**
 * lib/api.ts é importado por app/page.tsx e components/SearchForm.tsx, mas hoje não está
 * versionado (a regra "lib/" do .gitignore o ignora). Enquanto o arquivo não existir, este
 * plugin resolve "@/lib/api" para um stub que lança erro: assim os testes de componentes
 * (que fazem vi.mock) continuam rodando. Quando o arquivo real existir, o plugin não interfere.
 */
const STUB = path.join(raiz, "tests", "stubs", "lib-api-ausente.ts");
function stubLibApiAusente(): Plugin {
  const existe = ["ts", "tsx", "js"].some((ext) => fs.existsSync(path.join(raiz, "lib", `api.${ext}`)));
  return {
    name: "stub-lib-api-ausente",
    enforce: "pre",
    resolveId(id) {
      if (!existe && (id === "@/lib/api" || id.endsWith("/lib/api"))) return STUB;
      return null;
    },
  };
}

export default defineConfig({
  root: raiz,
  plugins: [stubLibApiAusente(), react()],
  resolve: {
    alias: { "@": raiz },
  },
  test: {
    environment: "jsdom",
    include: ["tests/**/*.test.{ts,tsx}"],
    setupFiles: ["tests/setup.ts"],
    restoreMocks: true,
    coverage: {
      provider: "v8",
      reportOnFailure: true,
      reportsDirectory: "coverage",
      reporter: ["text", "html", "lcov"],
      include: ["app/**/*.{ts,tsx}", "components/**/*.{ts,tsx}", "lib/**/*.{ts,tsx}", "types/**/*.ts"],
      exclude: ["app/layout.tsx", "**/*.d.ts", "tests/**"],
    },
  },
});
