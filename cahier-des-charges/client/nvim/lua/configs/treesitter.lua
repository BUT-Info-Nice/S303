local sae = require "configs.sae"
local config = require "nvchad.configs.treesitter"

config.ensure_installed = sae.treesitter_parsers

return config
