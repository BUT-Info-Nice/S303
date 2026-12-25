#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VENV_DIR="${ROOT_DIR}/.venv-weasyprint"

if [[ "${EUID}" -eq 0 ]]; then
  APT=(apt-get)
else
  APT=(sudo apt-get)
fi

# WeasyPrint depends on native Pango/Cairo/font libraries in addition to pip packages.
"${APT[@]}" update
"${APT[@]}" install -y \
  python3-venv \
  libcairo2 \
  libpango-1.0-0 \
  libpangoft2-1.0-0 \
  libgdk-pixbuf-2.0-0 \
  libffi8 \
  libfontconfig1 \
  libfreetype6 \
  shared-mime-info \
  fonts-dejavu-core

python3 -m venv "${VENV_DIR}"
"${VENV_DIR}/bin/python" -m pip install --upgrade pip
"${VENV_DIR}/bin/python" -m pip install -r "${ROOT_DIR}/projet/sysenv/requirements-weasyprint.txt"

"${VENV_DIR}/bin/python" - <<'PY'
from weasyprint import HTML
import markdown
print(f"WeasyPrint environment ready; Markdown {markdown.__version__}")
PY
