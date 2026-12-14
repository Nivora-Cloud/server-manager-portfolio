import unittest
from types import SimpleNamespace
from desktop_app.core.sizefmt import human_bytes, parse_size
from desktop_app.core.timefmt import format_timestamp
from desktop_app.core.setup.progress_markers import match_fraction, is_error
from desktop_app.core.setup.tls_derivation import tls_mode_for
from desktop_app.core.services.secret_masker import SecretMasker

class TestInfrastructureSamples(unittest.TestCase):
    def test_size_parsing(self):
        self.assertEqual(parse_size("12.3MB (virtual 1.2GB)"), 12300000)
        self.assertEqual(parse_size("1.5MiB"), 1572864)
        self.assertEqual(human_bytes(1024, binary=True), "1.0 KiB")

    def test_progress_and_error(self):
        self.assertEqual(match_fraction("Container Healthy"), 1.0)
        self.assertTrue(is_error("failed to start"))
        self.assertFalse(is_error("Error: network already exists"))

    def test_tls_mode(self):
        self.assertEqual(tls_mode_for(None), ("local", ""))
        company = SimpleNamespace(server_type="cloud", acme_email=" ops@example.invalid ")
        self.assertEqual(tls_mode_for(company), ("acme", "ops@example.invalid"))

    def test_diagnostic_redaction(self):
        self.assertEqual(SecretMasker.mask_dict({"token": "sample", "count": 2}), {"token": "[REDACTED]", "count": 2})
        self.assertEqual(SecretMasker.mask_text("password=sample"), "password=[REDACTED]")
        self.assertEqual(SecretMasker.mask_url("https://user:sample@example.invalid"), "https://[REDACTED]@example.invalid")

    def test_timestamp(self):
        self.assertEqual(format_timestamp("2031-01-01T12:00:00+03:00", "utc"), "2031-01-01 09:00")
        self.assertEqual(format_timestamp(None), "")

if __name__ == "__main__":
    unittest.main()
