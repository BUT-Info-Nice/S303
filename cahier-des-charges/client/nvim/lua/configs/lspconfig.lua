require("nvchad.configs.lspconfig").defaults()

local sae = require "configs.sae"

-- PHP 8.2 est la version fournie par Debian 12, utilisée pour le serveur du SAE.
vim.lsp.config("intelephense", {
  settings = {
    intelephense = {
      telemetry = { enabled = false },
      environment = { phpVersion = "8.2.12" },
      files = { maxSize = 1000000 },
    },
  },
})

-- Le client web du SAE utilise jQuery, sans TypeScript ni framework. ts_ls
-- fournit donc aussi les diagnostics et complétions pour le JavaScript.
vim.lsp.config("ts_ls", {
  init_options = {
    preferences = {
      includeCompletionsForModuleExports = true,
      includeCompletionsWithSnippetText = true,
    },
  },
})

-- SQL : sqlls fonctionne avec MySQL/MariaDB et PostgreSQL. Les connexions aux
-- bases restent à déclarer dans un fichier .sqllsrc.json propre à chaque poste.
vim.lsp.config("sqlls", {
  root_markers = { ".git", ".sqllsrc.json", "composer.json" },
})

vim.lsp.enable(sae.lsp_servers)
