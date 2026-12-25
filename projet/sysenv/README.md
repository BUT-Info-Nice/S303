# Environnement WeasyPrint pour le rapport

Le générateur cible WeasyPrint avec Markdown. WeasyPrint nécessite Pango, Cairo et plusieurs bibliothèques de rendu installées au niveau système; l'installation pip seule ne suffit pas.

## Installation Debian

Depuis la racine du dépôt :

```bash
bash projet/sysenv/setup-debian.sh
```

Le script installe les paquets natifs Debian, crée `.venv-weasyprint` à la racine du dépôt et installe les dépendances Python décrites dans `requirements-weasyprint.txt`. Il nécessite `sudo` si le shell n'est pas root et un accès aux dépôts apt et à PyPI.

## Génération du rapport

Le générateur `projet/generer_rapport_pdf.py` convertit maintenant le Markdown en HTML paginé, puis utilise WeasyPrint pour produire `projet/RAPPORT_SAE_S303.pdf`. Les textes de code restent du texte PDF sélectionnable; la mise en forme est pilotée par CSS.

Après l'installation des dépendances système et Python :

```bash
.venv-weasyprint/bin/python projet/generer_rapport_pdf.py
```

Pour inspecter le HTML généré sans appeler WeasyPrint :

```bash
.venv-weasyprint/bin/python projet/generer_rapport_pdf.py --html-preview
```

L'aperçu HTML est écrit dans `projet/RAPPORT_SAE_S303.preview.html`. L'environnement Arena courant ne fournit toujours pas `libpango-1.0-0`; le rendu PDF final doit donc être validé sur une machine Debian autorisée à installer les paquets apt décrits dans `setup-debian.sh`.
