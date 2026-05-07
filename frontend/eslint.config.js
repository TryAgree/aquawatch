import js from "@eslint/js";
import { defineConfig, globalIgnores } from "eslint/config";
import prettierConfig from "eslint-config-prettier/flat";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import globals from "globals";
import tseslint from "typescript-eslint";

// strictTypeChecked: D4=A 阿恩裁示，與 backend ruff 嚴格度對齊。
// 需要 type-aware rules → languageOptions.parserOptions.projectService=true。
export default defineConfig([
  globalIgnores(["dist", "coverage", "node_modules"]),
  {
    files: ["**/*.{ts,tsx}"],
    extends: [
      js.configs.recommended,
      tseslint.configs.strictTypeChecked,
      tseslint.configs.stylisticTypeChecked,
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite,
      prettierConfig, // 必須在最後，關閉與 Prettier 衝突的格式規則
    ],
    languageOptions: {
      globals: globals.browser,
      parserOptions: {
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
    rules: {
      // 元件 props 用 `interface` vs `type` 都接受
      "@typescript-eslint/consistent-type-definitions": "off",
    },
  },
  {
    // 測試檔案放寬：允許 jest-dom matcher 不被 type-check 規則卡住
    files: ["**/*.test.{ts,tsx}", "src/test-setup.ts"],
    rules: {
      "@typescript-eslint/no-unsafe-call": "off",
      "@typescript-eslint/no-unsafe-member-access": "off",
    },
  },
]);
