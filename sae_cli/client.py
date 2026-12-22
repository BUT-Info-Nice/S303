from __future__ import annotations

import os
from pathlib import Path

from .config import Settings
from .runtime import Runtime

CLIENT_CHECK = r'''set +e
check_command() {
  local label="$1" command_name="$2" version
  if command -v "$command_name" >/dev/null 2>&1; then
    version="$("$command_name" --version 2>/dev/null | head -n 1)"
    printf '[OK]      %-18s %s (%s)\n' "$label" "$(command -v "$command_name")" "${version:-version non affichée}"
  else
    printf '[ABSENT]  %s\n' "$label"
  fi
}
if command -v nvim >/dev/null 2>&1 && nvim --version 2>/dev/null | head -n 1 | grep -Eq 'NVIM v(0\.(11|[1-9][0-9])|[1-9][0-9])'; then
  printf '[OK]      Neovim >= 0.11    %s\n' "$(nvim --version | head -n 1)"
else
  printf '[ABSENT]  Neovim récent (version minimale 0.11)\n'
fi
if [[ -f "$HOME/.config/nvim/init.lua" ]] && grep -RqiE 'NvChad|nvchad' "$HOME/.config/nvim" --include='*.lua' 2>/dev/null; then
  printf '[OK]      NVChad configuré dans %s\n' "$HOME/.config/nvim"
else
  printf '[ABSENT]  Configuration NVChad pour %s\n' "$USER"
fi
check_command VSCodium codium
check_command Brave brave-browser
printf '\nAutres outils client déployés par la configuration SAE :\n'
for package in xfce4 firefox-esr thunderbird filezilla kitty git ripgrep unzip nodejs npm php-cli; do
  version="$(dpkg-query -W -f='${Version}' "$package" 2>/dev/null)"
  if [[ -n "$version" ]]; then printf '[OK]      %-18s %s\n' "$package" "$version"; else printf '[ABSENT]  %s\n' "$package"; fi
done
'''


class ClientActions:
    def __init__(self, settings: Settings, runtime: Runtime):
        self.settings = settings
        self.runtime = runtime

    def report(self) -> None:
        self.runtime.require_vbox()
        self.runtime.info(
            f"Vérification de sae-client via SSH (port {self.settings.client_port}); "
            "aucun paquet ni fichier ne sera modifié."
        )
        self.runtime.ssh_script("client", CLIENT_CHECK)

    def configure(self) -> None:
        self.runtime.require_vbox()
        script = self.settings.scripts_dir / "config-vm.sh"
        self.runtime.require_file(script)
        self.runtime.info("Contrôle préalable des logiciels actuellement présents :")
        self.report()
        if not self.runtime.confirm("Installer/configurer maintenant les éléments manquants sur sae-client ?"):
            self.runtime.info("Installation annulée.")
            return
        self.runtime.info("Configuration idempotente du poste client : seuls les composants manquants sont installés.")
        env = os.environ.copy()
        env["SAE_CLIENT_PORT"] = str(self.settings.client_port)
        env.setdefault("SAE_VM_BACKEND", self.settings.vm_backend)
        self.runtime.command([str(script), "client"], cwd=self.settings.root, env=env)
        self.runtime.info("Rapport après configuration :")
        self.report()

    def create_vm(self) -> None:
        self.runtime.require_vbox()
        installer = self.settings.scripts_dir / "install-vm.sh"
        configurator = self.settings.scripts_dir / "config-vm.sh"
        self.runtime.require_file(installer)
        self.runtime.require_file(configurator)
        self.runtime.info("Création/reprise de sae-client, puis installation des outils de poste de travail.")
        if not self.runtime.confirm("Continuer ?"):
            self.runtime.info("Action annulée.")
            return
        env = os.environ.copy()
        env["SAE_CLIENT_PORT"] = str(self.settings.client_port)
        env.setdefault("SAE_VM_BACKEND", self.settings.vm_backend)
        self.runtime.command([str(installer), "client"], cwd=self.settings.root, env=env)
        self.runtime.command([str(configurator), "client"], cwd=self.settings.root, env=env)
