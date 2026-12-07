import unittest
from core.utils.validators import validate_url, public_ip

class ValidationTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_url("https://example.com").hostname, "example.com")
    def test_invalid(self):
        for url in ("file:///etc/passwd", "https://user@example.com", "https://example.com:99999", "https://bad host"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_url(url)
    def test_private(self):
        with self.assertRaises(ValueError):
            public_ip("127.0.0.1")
