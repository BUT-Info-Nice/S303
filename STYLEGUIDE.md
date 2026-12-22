# Conventions de code

Les conventions automatisées sont exécutées localement et en CI avant intégration.

- **Python** : Ruff pour le formatage, le lint et les erreurs simples (`ruff format .` puis `ruff check .`). Cible Python 3.10+, largeur 100 colonnes.
- **HTML, CSS, JavaScript** : Prettier 3, configuration versionnée dans `.prettierrc.json`; lancer `npm ci`, puis `npm run format` ou `npm run format:check`.
- **PHP** : PHP-CS-Fixer avec règles PSR-12, règles versionnées dans `.php-cs-fixer.php`; `composer install`, puis `composer format:php` ou `composer format:php:check`.

Les changements de formatage doivent rester séparés des changements fonctionnels lorsque cela facilite la revue. Les scripts de formatage ne sont pas exécutés sur les PDF, les fichiers générés, `vendor/`, les dépendances ou les sorties de build.
