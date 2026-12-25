# Environnement WeasyPrint pour le rapport

Le générateur cible WeasyPrint avec Markdown. WeasyPrint nécessite Pango, Cairo et plusieurs bibliothèques de rendu installées au niveau système; l'installation pip seule ne suffit pas.

## Installation Debian

Depuis la racine du dépôt :

```bash
bash projet/sysenv/setup-debian.sh
```

Le script installe les paquets natifs Debian, crée `.venv-weasyprint` à la racine du dépôt et installe les dépendances Python décrites dans `requirements-weasyprint.txt`. Il nécessite `sudo` si le shell n'est pas root et un accès aux dépôts apt et à PyPI.

## État de la migration

Ce dossier prépare l'environnement requis, mais le générateur actuel `projet/generer_rapport_pdf.py` utilise encore ReportLab. La conversion du générateur vers WeasyPrint et sa validation restent à effectuer après installation réussie des bibliothèques natives.

Le conteneur Arena ne possède pas `libpango-1.0-0`, et ses dépôts apt ne sont pas accessibles depuis cet environnement. Le script d'installation est fourni pour une machine Debian autorisée à utiliser apt; l'import de WeasyPrint doit réussir avant de migrer et valider le générateur.
