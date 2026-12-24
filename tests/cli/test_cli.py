import re
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_cli.config import Settings
from sae_cli.runtime import CommandError, Runtime
from sae_cli.server import sh_quote, valid_domain, valid_test_database
from sae_cli.sql_questions import SQL_QUESTIONS, categories, show_query, sql_questions_menu
from sae_cli.schema_guide import TABLES, extract_create_table_statements, schema_guide_menu
from sae_cli.mvc_guide import SECTIONS as MVC_SECTIONS, mvc_guide_menu


class SettingsTests(unittest.TestCase):
    def test_virtualbox_defaults_and_root(self):
        with patch.dict("os.environ", {}, clear=True):
            settings = Settings.from_env(Path("/tmp/demo"))
        self.assertEqual(settings.server_port, 2222)
        self.assertEqual(settings.client_port, 2232)
        self.assertEqual(settings.root, Path("/tmp/demo").resolve())

    def test_qemu_default_ports(self):
        with patch.dict("os.environ", {"SAE_VM_BACKEND": "qemu"}, clear=True):
            settings = Settings.from_env()
        self.assertEqual((settings.server_port, settings.client_port), (3222, 3232))

    def test_vm_backend_must_be_supported(self):
        with patch.dict("os.environ", {"SAE_VM_BACKEND": "unknown"}, clear=True):
            with self.assertRaises(ValueError):
                Settings.from_env()

    def test_client_ssh_uses_configured_port(self):
        settings = Settings.from_env(Path("/tmp/demo"))
        argv = Runtime(settings).ssh_argv("client")
        self.assertEqual(argv[argv.index("-p") + 1], "2232")
        self.assertEqual(argv[-1], "sae@127.0.0.1")

    def test_missing_vbox_has_clear_error(self):
        runtime = Runtime(Settings.from_env(Path("/tmp/demo")))
        with patch("sae_cli.runtime.shutil.which", return_value=None):
            with self.assertRaisesRegex(CommandError, "hôte VirtualBox"):
                runtime.require_vbox()


class SQLQuestionTests(unittest.TestCase):
    def test_catalogue_has_many_questions_across_categories(self):
        self.assertGreaterEqual(len(SQL_QUESTIONS), 25)
        self.assertGreaterEqual(len(categories()), 5)
        self.assertEqual(len({item.question for item in SQL_QUESTIONS}), len(SQL_QUESTIONS))

    def test_all_examples_are_read_only_selects(self):
        for item in SQL_QUESTIONS:
            with self.subTest(question=item.question):
                self.assertTrue(item.query.lstrip().upper().startswith("SELECT"))
                self.assertTrue(item.query.rstrip().endswith(";"))
                self.assertNotRegex(item.query.upper(), r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE)\b")

    def test_print_selected_query(self):
        from io import StringIO
        import contextlib
        output = StringIO()
        with contextlib.redirect_stdout(output):
            show_query(SQL_QUESTIONS[0])
        self.assertIn(SQL_QUESTIONS[0].question, output.getvalue())
        self.assertIn(SQL_QUESTIONS[0].query, output.getvalue())

    def test_interactive_choice_prints_chosen_query(self):
        from io import StringIO
        import contextlib
        with patch("builtins.input", side_effect=["1", "1", "", "0", "0"]):
            output = StringIO()
            with contextlib.redirect_stdout(output):
                sql_questions_menu()
        self.assertIn(SQL_QUESTIONS[0].query, output.getvalue())


class SchemaGuideTests(unittest.TestCase):
    def test_all_ddl_tables_have_complete_column_explanations(self):
        from pathlib import Path
        schema = Path("projet/back/config/database.sql").read_text(encoding="utf-8")
        statements = extract_create_table_statements(schema)
        self.assertEqual(set(statements), set(TABLES))
        for table, ddl in statements.items():
            with self.subTest(table=table):
                columns = set(re.findall(r"^\s*`([a-zA-Z0-9_]+)`\s+", ddl, re.MULTILINE))
                self.assertEqual(columns, set(TABLES[table].columns))

    def test_table_panel_prints_actual_create_statement(self):
        from io import StringIO
        import contextlib
        with patch("builtins.input", side_effect=["1", "", "0"]):
            output = StringIO()
            with contextlib.redirect_stdout(output):
                schema_guide_menu()
        self.assertIn("TABLE : clients", output.getvalue())
        self.assertIn("CREATE TABLE IF NOT EXISTS `clients`", output.getvalue())
        self.assertIn("clé primaire", output.getvalue())

    def test_full_panel_explains_every_schema_table(self):
        from io import StringIO
        import contextlib
        with patch("builtins.input", side_effect=["a", "", "0"]):
            output = StringIO()
            with contextlib.redirect_stdout(output):
                schema_guide_menu()
        for table in TABLES:
            with self.subTest(table=table):
                self.assertIn(f"TABLE : {table}", output.getvalue())
                self.assertIn(f"CREATE TABLE IF NOT EXISTS `{table}`", output.getvalue())


class ServerRenderedViewTests(unittest.TestCase):
    def test_checkout_template_lives_in_backend_and_has_invoice_type_control(self):
        root = Path(__file__).resolve().parents[2]
        template = (root / "projet/back/app/Views/pages/checkout.php").read_text(encoding="utf-8")
        self.assertIn('id="invoice-type"', template)
        self.assertIn('value="annuelle"', template)
        self.assertFalse((root / "projet/front/client/checkout.html").exists())
        self.assertTrue((root / "projet/back/app/Controllers/PageController.php").is_file())
        self.assertTrue((root / "projet/back/app/Core/View.php").is_file())
        self.assertFalse((root / "projet/front/assets/js/router.js").exists())
        self.assertFalse((root / "projet/front/assets/js/views").exists())


class MVCGuideTests(unittest.TestCase):
    def test_guide_explains_all_roles_and_real_flows(self):
        full_text = "\n".join(section.title + "\n" + section.body for section in MVC_SECTIONS)
        for expected in (
            "M — Modèle", "C — Contrôleur", "V — Vue", "GET /api/offers",
            "POST /api/cart", "View::render()", "paiement reste simulé",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, full_text)

    def test_mvc_panel_prints_selected_section(self):
        from io import StringIO
        import contextlib
        with patch("builtins.input", side_effect=["1", "", "0"]):
            output = StringIO()
            with contextlib.redirect_stdout(output):
                mvc_guide_menu()
        self.assertIn("Vue d’ensemble : MVC avec rendu serveur", output.getvalue())
        self.assertIn("PageController → View::render()", output.getvalue())


class DomainTests(unittest.TestCase):
    def test_php_test_database_must_be_dedicated(self):
        for candidate in ("datamining", "datamining_test_backup", "bad-name_test", "_test"):
            with self.subTest(candidate=candidate):
                self.assertFalse(valid_test_database(candidate))
        self.assertTrue(valid_test_database("datamining_test"))
        self.assertTrue(valid_test_database("sae_tests"))

    def test_valid_fqdn(self):
        self.assertTrue(valid_domain("shop.webclient.fr"))
        self.assertTrue(valid_domain("a1.example.test"))

    def test_reject_invalid_domain(self):
        for candidate in ("localhost", "-bad.example", "bad-.example", "bad..example", "bad example.fr"):
            with self.subTest(candidate=candidate):
                self.assertFalse(valid_domain(candidate))

    def test_shell_quote(self):
        self.assertEqual(sh_quote("a'b"), "'a'\\''b'")


if __name__ == "__main__":
    unittest.main()
