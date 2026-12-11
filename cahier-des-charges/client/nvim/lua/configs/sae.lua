-- Configuration linguistique du SAE S3.01 DataMining.
-- Les noms de serveurs LSP et les noms de paquets Mason sont volontairement
-- séparés : ts_ls (serveur) correspond à typescript-language-server (Mason).
local M = {}

M.lsp_servers = {
  "lua_ls",
  "html",
  "cssls",
  "ts_ls",
  "jsonls",
  "bashls",
  "sqlls",
  "intelephense",
  "yamlls",
  "emmet_language_server",
}

M.mason_packages = {
  -- Serveurs de langage
  "lua-language-server",
  "html-lsp",
  "css-lsp",
  "typescript-language-server",
  "json-lsp",
  "bash-language-server",
  "sqlls",
  "intelephense",
  "yaml-language-server",
  "emmet-language-server",
  -- Formateurs
  "stylua",
  "prettier",
  "shfmt",
  "php-cs-fixer",
  "sql-formatter",
}

M.treesitter_parsers = {
  "lua",
  "luadoc",
  "vim",
  "vimdoc",
  "bash",
  "php",
  "javascript",
  "typescript",
  "html",
  "css",
  "json",
  "sql",
  "yaml",
  "markdown",
}

M.formatters_by_ft = {
  lua = { "stylua" },
  php = { "php_cs_fixer" },
  javascript = { "prettier" },
  javascriptreact = { "prettier" },
  typescript = { "prettier" },
  typescriptreact = { "prettier" },
  css = { "prettier" },
  scss = { "prettier" },
  html = { "prettier" },
  json = { "prettier" },
  jsonc = { "prettier" },
  yaml = { "prettier" },
  markdown = { "prettier" },
  sh = { "shfmt" },
  bash = { "shfmt" },
  sql = { "sql_formatter" },
}

return M
