local sae = require "configs.sae"

return {
  formatters_by_ft = sae.formatters_by_ft,
  formatters = {
    php_cs_fixer = {
      prepend_args = { "--rules=@PSR12" },
    },
  },
  format_on_save = {
    timeout_ms = 1000,
    lsp_format = "fallback",
  },
}
