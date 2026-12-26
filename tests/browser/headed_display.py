#!/usr/bin/env python3
"""Écran virtuel pour les tests Playwright lancés avec `--headed`.

La recette tourne souvent sur un serveur sans serveur graphique (`DISPLAY` et
`WAYLAND_DISPLAY` absents) : plutôt que de refuser `--headed`, le test se relance
lui-même, avec les mêmes arguments (`sys.executable` + `sys.argv`), sous
`xvfb-run -a` (paquet Debian `xvfb`). Le code de sortie de la relance est propagé
tel quel, donc les codes 0 / 1 / 2 des runners ne changent pas.

Utilisation dans un test :

    try:
        wrapped = ensure_display(args.headed, echo=note)
    except DisplayUnavailable as error:
        raise BlockedPrerequisite(f"--headed sans serveur graphique ({error}) …") from error
    if wrapped is not None:
        return wrapped
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Callable

# Marqueur posé dans l'environnement de la relance : empêche toute récursion si
# `xvfb-run` ne fournit pas de `DISPLAY` exploitable.
XVFB_GUARD = "_SAE_HEADED_XVFB_WRAPPED"

REMEDY = (
    "installez `xvfb` (`sudo apt install -y xvfb`) ou retirez --headed "
    "(headless par défaut); aucune ressource créée."
)


class DisplayUnavailable(RuntimeError):
    """`--headed` demandé sans serveur graphique et sans `xvfb-run` utilisable."""


def has_display() -> bool:
    """Vrai si l'environnement annonce un serveur graphique X11 ou Wayland."""
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def ensure_display(
    headed: bool,
    argv: list[str] | None = None,
    echo: Callable[[str], None] | None = None,
) -> int | None:
    """Garantit un écran quand `headed` est demandé.

    Retourne le code de sortie de la relance sous `xvfb-run -a` (l'appelant doit alors
    sortir avec ce code) ou None lorsque le test doit continuer normalement (`headed`
    désactivé, ou écran déjà présent).

    Lève `DisplayUnavailable` si `--headed` est demandé sans écran et sans `xvfb-run`
    utilisable : aucun test n'est lancé, aucune ressource n'est créée.
    """
    if not headed or has_display():
        return None
    if os.environ.get(XVFB_GUARD):
        raise DisplayUnavailable("`xvfb-run -a` n'a pas fourni de DISPLAY exploitable")
    xvfb_run = shutil.which("xvfb-run")
    if not xvfb_run:
        raise DisplayUnavailable("`xvfb-run` introuvable")
    if echo is not None:
        echo(
            "aucun serveur graphique (DISPLAY/WAYLAND_DISPLAY absents) : "
            "relance de la même commande sous `xvfb-run -a`"
        )
    command = [xvfb_run, "-a", sys.executable, *(argv if argv is not None else sys.argv)]
    env = {**os.environ, XVFB_GUARD: "1"}
    return subprocess.run(command, env=env, check=False).returncode
