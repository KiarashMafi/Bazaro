import json
import os
import subprocess
import sys
from pathlib import Path

from django.test import SimpleTestCase

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_settings_env(**overrides):
    """Load Bazaro settings in a clean subprocess with the given environment."""
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("DJANGO_", "CORS_", "SECURE_", "SESSION_COOKIE_", "CSRF_COOKIE_", "DB_", "DATA_UPLOAD_", "FILE_UPLOAD_", "STATIC_ROOT", "MEDIA_ROOT"))
    }
    env.pop("DATABASE_URL", None)
    env.update({key: str(value) for key, value in overrides.items()})

    code = (
        "import json;"
        "from Bazaro import settings;"
        "keys = ['DEBUG', 'SECRET_KEY', 'ALLOWED_HOSTS', 'CORS_ALLOWED_ORIGINS', "
        "'SECURE_SSL_REDIRECT', 'SESSION_COOKIE_SECURE', 'CSRF_COOKIE_SECURE', "
        "'SECURE_HSTS_SECONDS', 'STATIC_ROOT', 'MEDIA_ROOT', 'DATABASES'];"
        "print(json.dumps({k: getattr(settings, k) for k in keys}, default=str))"
    )
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )


class ProductionSettingsTests(SimpleTestCase):
    def test_debug_defaults_to_false_and_secret_is_required(self):
        result = load_settings_env()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY", result.stderr)

    def test_production_settings_come_from_env(self):
        result = load_settings_env(
            DJANGO_SECRET_KEY="test-secret-from-env",
            DJANGO_DEBUG=False,
            DJANGO_ALLOWED_HOSTS="shop.example.com,api.example.com",
            CORS_ALLOWED_ORIGINS="https://shop.example.com",
            DJANGO_CSRF_TRUSTED_ORIGINS="https://shop.example.com",
            DATABASE_URL="postgresql://bazaro:secret@localhost:5432/bazaro",
            MEDIA_ROOT=str(PROJECT_ROOT / "custom-media"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        values = json.loads(result.stdout.strip())

        self.assertFalse(values["DEBUG"])
        self.assertEqual(values["SECRET_KEY"], "test-secret-from-env")
        self.assertEqual(values["ALLOWED_HOSTS"], ["shop.example.com", "api.example.com"])
        self.assertEqual(values["CORS_ALLOWED_ORIGINS"], ["https://shop.example.com"])
        self.assertTrue(values["SECURE_SSL_REDIRECT"])
        self.assertTrue(values["SESSION_COOKIE_SECURE"])
        self.assertTrue(values["CSRF_COOKIE_SECURE"])
        self.assertEqual(values["SECURE_HSTS_SECONDS"], 31536000)
        self.assertEqual(values["MEDIA_ROOT"], str(PROJECT_ROOT / "custom-media"))
        database = values["DATABASES"]["default"]
        self.assertEqual(database["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(database["NAME"], "bazaro")
        self.assertEqual(database["USER"], "bazaro")
        self.assertEqual(database["PASSWORD"], "secret")

    def test_debug_mode_has_local_defaults_without_hardcoded_secret(self):
        result = load_settings_env(DJANGO_DEBUG="True")
        self.assertEqual(result.returncode, 0, result.stderr)
        values = json.loads(result.stdout.strip())

        self.assertTrue(values["DEBUG"])
        self.assertTrue(values["SECRET_KEY"].startswith("django-insecure-"))
        self.assertIn("localhost", values["ALLOWED_HOSTS"])
        self.assertIn("http://localhost:5173", values["CORS_ALLOWED_ORIGINS"])
        self.assertFalse(values["SECURE_SSL_REDIRECT"])
        self.assertEqual(values["SECURE_HSTS_SECONDS"], 0)
