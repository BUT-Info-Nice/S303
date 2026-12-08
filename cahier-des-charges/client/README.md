# Configuration NVChad du poste client

Le poste client dispose aussi de **VSCodium** comme éditeur graphique, installé
depuis le dépôt officiel VSCodium. Cette couche NVChad est copiée dans
`~/.config/nvim` de `sae` par `scripts/config-vm.sh`. Elle conserve le starter
NVChad et ne modifie pas les fichiers internes de NvChad/NvChad.

## Langages du SAE

| Langage / usage | LSP | Formateur |
| --- | --- | --- |
| PHP (MVC, API) | `intelephense` | `php-cs-fixer` |
| JavaScript / jQuery | `ts_ls` | `prettier` |
| HTML / CSS | `html`, `cssls`, `emmet_language_server` | `prettier` |
| JSON / YAML | `jsonls`, `yamlls` | `prettier` |
| SQL (MariaDB / PostgreSQL) | `sqlls` | `sql-formatter` |
| Bash / scripts système | `bashls` | `shfmt` |
| Lua (configuration Neovim) | `lua_ls` | `stylua` |

Les parseurs Tree-sitter correspondants sont également déclarés. Mason installe
les outils au démarrage de Neovim ; Conform formate automatiquement les fichiers
enregistrés pour les types de fichier ci-dessus.

Node.js/npm, PHP CLI et les extensions PHP nécessaires sont installés dans la VM
pour exécuter les serveurs de langage et les formateurs. Aucun accès à une base
de données n'est enregistré dans le dépôt : les connexions SQL sont propres à
chaque poste.

## Commandes utiles dans Neovim

```text
:Lazy sync          mettre à jour les plugins
:Mason              gérer les LSP et formateurs
:checkhealth        vérifier l'installation
:LspInfo            voir le serveur de langage actif
:ConformInfo        voir les formateurs actifs
```

## Références techniques

- [NVChad — LSP](https://nvchad.com/docs/config/lsp/) : API `vim.lsp.config`,
  `vim.lsp.enable` et séparation avec Mason.
- [NVChad — recettes](https://nvchad.com/docs/recipes/) : configuration déclarative
  de plusieurs serveurs.
- [NVChad — installation](https://nvchad.com/docs/quickstart/install/) : Neovim
  0.11 minimum et utilisation du starter.
- [Mason — catalogue](https://mason-registry.dev/registry/list) : noms exacts des
  paquets, différents des noms de serveurs LSP.
- [Brave — installation Linux](https://brave.com/linux/) : dépôt APT officiel.
- [VSCodium — installation Linux](https://vscodium.com/) : dépôt APT officiel.
