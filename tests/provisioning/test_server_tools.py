from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from sae_provision.install_server.config import InstallConfig
from sae_provision.verify.context import Context


class ServerToolConfigTests(unittest.TestCase):
    def test_install_config_uses_env_branch_and_project(self):
        with patch.dict(os.environ, {"SAE_REPO_BRANCH": "release", "SAE_PROJECT_DIR": "/srv/sae"}):
            config = InstallConfig.from_env(Path("/repo/cahier-des-charges/scripts"))
        self.assertEqual(config.branch, "release")
        self.assertEqual(config.project_dir, Path("/srv/sae"))

    def test_verify_context_rejects_unsafe_database_name(self):
        with patch.dict(os.environ, {"DB_NAME": "db;DROP TABLE x"}, clear=True):
            with self.assertRaises(ValueError):
                Context.from_env()

    def test_verify_context_supports_directory_overrides(self):
        env = {"SAE_BACK_DIR": "/srv/back", "SAE_FRONT_DIR": "/srv/front",
               "SAE_SERVER_ROOT": "/srv/www", "SAE_API_URL": "http://localhost/api"}
        with patch.dict(os.environ, env, clear=True):
            ctx = Context.from_env()
        self.assertEqual(ctx.back_dir, Path("/srv/back"))
        self.assertEqual(ctx.front_dir, Path("/srv/front"))
        self.assertEqual(ctx.api_url, "http://localhost/api")


if __name__ == "__main__":
    unittest.main()
