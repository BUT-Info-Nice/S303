local config = require "nvchad.configs.mason"
local sae = require "configs.sae"

-- Mason distingue les paquets installés des serveurs activés dans lspconfig.
config.ensure_installed = sae.mason_packages

return config
