import importlib
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import environ
from django.apps import AppConfig
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase


class DjangoFoundationSettingsTests(SimpleTestCase):
    def test_shared_settings_use_backend_root_and_env_file(self):
        from config.settings import base

        backend_root = Path(__file__).resolve().parents[2]
        self.assertEqual(base.BASE_DIR, backend_root)
        self.assertEqual(base.ENV_FILE, backend_root / ".env")
        self.assertEqual(base.DEFAULT_AUTO_FIELD, "django.db.models.BigAutoField")

    def test_test_settings_use_in_memory_sqlite(self):
        from django.conf import settings

        self.assertEqual(
            settings.DATABASES["default"],
            {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": ":memory:",
            },
        )

    def test_test_settings_import_without_database_url_or_local_env(self):
        backend_root = Path(__file__).resolve().parents[2]
        child_environment = os.environ.copy()
        child_environment.pop("DATABASE_URL", None)
        child_environment.pop("SECRET_KEY", None)
        child_environment["DJANGO_SETTINGS_MODULE"] = "config.settings.test"
        child_environment["PYTHONPATH"] = os.pathsep.join(
            filter(
                None,
                [str(backend_root), child_environment.get("PYTHONPATH", "")],
            )
        )
        probe = """
from unittest.mock import patch
import environ

with patch.object(environ.Env, "read_env", side_effect=AssertionError(".env loaded")):
    with patch.object(environ.Env, "db", side_effect=AssertionError("DATABASE_URL parsed")):
        from django.conf import settings
        database = settings.DATABASES["default"]
        secret_key = settings.SECRET_KEY

assert database["ENGINE"] == "django.db.backends.sqlite3"
assert database["NAME"] == ":memory:"
assert secret_key == "flowforge-test-only-secret-do-not-use-outside-tests"
print("isolated test settings verified")
"""

        result = subprocess.run(
            [sys.executable, "-c", probe],
            cwd=backend_root,
            env=child_environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("isolated test settings verified", result.stdout)

    def _run_settings_probe(self, settings_module, probe, environment):
        backend_root = Path(__file__).resolve().parents[2]
        child_environment = {
            "DJANGO_SETTINGS_MODULE": settings_module,
            "PYTHONPATH": str(backend_root),
            **environment,
        }
        return subprocess.run(
            [sys.executable, "-c", probe],
            cwd=backend_root,
            env=child_environment,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_environment_precedence_and_local_database_configuration(self):
        probe = """
import environ
from unittest.mock import patch

def read_dotenv_defaults(_path):
    import os
    os.environ.setdefault("DATABASE_URL", "postgresql://localhost/env_file_value")
    os.environ.setdefault("SECRET_KEY", "env-file-test-secret")

with patch.object(environ.Env, "read_env", side_effect=read_dotenv_defaults):
    from django.conf import settings
    database = settings.DATABASES["default"]

assert settings.SECRET_KEY == "external-test-secret"
assert database["NAME"] == "runtime_test"
assert database["CONN_MAX_AGE"] == 600
assert database["CONN_HEALTH_CHECKS"] is True
print("local settings isolated probe passed")
"""
        result = self._run_settings_probe(
            "config.settings.local",
            probe,
            {
                "DATABASE_URL": "postgresql://localhost/runtime_test",
                "SECRET_KEY": "external-test-secret",
            },
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("local settings isolated probe passed", result.stdout)

    def test_production_database_configuration_in_isolated_environment(self):
        probe = """
import environ
from unittest.mock import patch

with patch.object(environ.Env, "read_env"):
    from django.conf import settings

    assert settings.DEBUG is False
    assert settings.ALLOWED_HOSTS == ["flowforge.example.test"]
    assert settings.SECRET_KEY == "production-test-secret"
    assert settings.DATABASES["default"]["NAME"] == "production_test"
    assert settings.DATABASES["default"]["CONN_MAX_AGE"] == 600
    assert settings.DATABASES["default"]["CONN_HEALTH_CHECKS"] is True
    assert settings.SECURE_SSL_REDIRECT is True
    assert settings.SESSION_COOKIE_SECURE is True
    assert settings.CSRF_COOKIE_SECURE is True

print("production settings isolated probe passed")
"""
        result = self._run_settings_probe(
            "config.settings.production",
            probe,
            {
                "DATABASE_URL": "postgresql://localhost/production_test",
                "SECRET_KEY": "production-test-secret",
                "ALLOWED_HOSTS": "flowforge.example.test",
            },
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("production settings isolated probe passed", result.stdout)

    def test_production_settings_require_allowed_hosts(self):
        probe = """
import environ
from unittest.mock import patch

with patch.object(environ.Env, "read_env"):
    from django.conf import settings
    print(settings.DEBUG)
"""
        result = self._run_settings_probe(
            "config.settings.production",
            probe,
            {
                "DATABASE_URL": "postgresql://localhost/production_test",
                "SECRET_KEY": "production-test-secret",
                "ALLOWED_HOSTS": "",
            },
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ALLOWED_HOSTS must be configured", result.stderr)

    def test_app_config_names_match_module_packages(self):
        app_configs = {
            "modules.executions.apps.ExecutionsConfig": "modules.executions",
            "modules.health.apps.HealthConfig": "modules.health",
            "modules.identity.apps.IdentityConfig": "modules.identity",
            "modules.notifications.apps.NotificationsConfig": "modules.notifications",
            "modules.organizations.apps.OrganizationsConfig": "modules.organizations",
            "modules.workflows.apps.WorkflowsConfig": "modules.workflows",
        }

        for import_path, expected_name in app_configs.items():
            with self.subTest(app_config=import_path):
                app_config = AppConfig.create(import_path)
                self.assertEqual(app_config.name, expected_name)
                self.assertEqual(app_config.label, expected_name.rsplit(".", 1)[1])

    def test_manage_py_recognizes_test_command_after_global_options(self):
        manage_path = Path(__file__).resolve().parents[2] / "manage.py"
        spec = importlib.util.spec_from_file_location("flowforge_manage", manage_path)
        manage = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(manage)

        self.assertEqual(
            manage._management_command(
                ["--settings", "config.settings.local", "test", "modules"]
            ),
            "test",
        )
        self.assertEqual(
            manage._management_command(["--verbosity", "2", "test"]),
            "test",
        )
        self.assertEqual(
            manage._management_command(["--pythonpath", "backend", "test"]),
            "test",
        )
        self.assertEqual(
            manage._settings_option(["test", "--settings=config.settings.test"]),
            "config.settings.test",
        )

    def test_manage_py_rejects_local_settings_for_test_command(self):
        manage_path = Path(__file__).resolve().parents[2] / "manage.py"
        spec = importlib.util.spec_from_file_location("flowforge_manage", manage_path)
        manage = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(manage)

        with patch.object(
            manage.sys,
            "argv",
            ["manage.py", "--settings=config.settings.local", "test"],
        ):
            with self.assertRaisesRegex(SystemExit, "Tests must use config.settings.test"):
                manage.main()

    def test_production_settings_default_to_secure_transport(self):
        values = {
            "SECRET_KEY": "settings-test-secret",
            "DATABASE_URL": "postgresql://localhost/runtime_test",
            "ALLOWED_HOSTS": "flowforge.example.test",
        }
        with patch.dict(os.environ, values, clear=True):
            with patch.object(environ.Env, "read_env"):
                production = importlib.reload(
                    importlib.import_module("config.settings.production")
                )

        self.assertFalse(production.DEBUG)
        self.assertEqual(production.ALLOWED_HOSTS, ["flowforge.example.test"])
        self.assertTrue(production.SECURE_SSL_REDIRECT)
        self.assertTrue(production.SESSION_COOKIE_SECURE)
        self.assertTrue(production.CSRF_COOKIE_SECURE)

    def test_production_settings_require_allowed_hosts(self):
        values = {
            "SECRET_KEY": "settings-test-secret",
            "DATABASE_URL": "postgresql://localhost/runtime_test",
            "ALLOWED_HOSTS": "",
        }
        with patch.dict(os.environ, values, clear=True):
            with patch.object(environ.Env, "read_env"):
                with self.assertRaises(ImproperlyConfigured):
                    importlib.reload(
                        importlib.import_module("config.settings.production")
                    )
