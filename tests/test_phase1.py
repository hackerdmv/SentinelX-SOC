import unittest
from core.detection.risk_engine import classify
from core.blocking.firewall_blocker import block_ip, block_domain

class PhaseOneTests(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(classify()["severity"], "INCONCLUSIVO")
    def test_unavailable(self):
        self.assertEqual(classify({"risk_score": 0})["severity"], "INCONCLUSIVO")
    def test_clamp(self):
        self.assertEqual(classify({"risk_score": 155})["final_score"], 100)
    def test_malicious(self):
        self.assertEqual(classify({"risk_score": 0, "virustotal": {"enabled": True, "status": "completed", "malicious": 1}})["severity"], "CRÍTICO")
    def test_simulation(self):
        self.assertEqual(block_ip("192.0.2.1")["status"], "simulated")
        self.assertEqual(block_domain("example.com")["status"], "simulated")
    def test_invalid_ip(self):
        with self.assertRaises(ValueError):
            block_ip("invalid")

if __name__ == "__main__":
    unittest.main()
