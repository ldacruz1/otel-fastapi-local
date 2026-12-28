from __future__ import annotations

import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class ScaffoldContractTests(unittest.TestCase):
    def test_expected_tree_exists(self):
        expected = [
            "app/main.py",
            "app/requirements.txt",
            "app/Dockerfile",
            "collector/otel-collector-config.yaml",
            "prometheus/prometheus.yml",
            "grafana/provisioning/datasources/datasource.yml",
            "grafana/provisioning/dashboards/dashboard.yml",
            "docker-compose.yml",
            "README.md",
        ]
        for relative in expected:
            with self.subTest(relative=relative):
                self.assertTrue((ROOT / relative).is_file())

    def test_application_is_valid_python_syntax(self):
        source = (ROOT / "app/main.py").read_text(encoding="utf-8")
        ast.parse(source)

    def test_configuration_contracts_are_local(self):
        compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        collector = (ROOT / "collector/otel-collector-config.yaml").read_text(encoding="utf-8")
        self.assertIn("OTEL_EXPORTER_OTLP_ENDPOINT: http://collector:4318", compose)
        self.assertIn("prometheus:", compose)
        self.assertIn("grafana:", compose)
        self.assertIn("receivers:", collector)
        self.assertIn("exporters:", collector)
        self.assertIn("0.0.0.0:8889", collector)

    def test_no_credentials_or_external_urls_in_scaffold(self):
        text = "\n".join(
            path.read_text(encoding="utf-8")
            for path in ROOT.rglob("*")
            if path.is_file()
            and path.suffix in {".py", ".txt", ".yaml", ".yml", ".md", ""}
            and path.name != "test_scaffold.py"
        )
        self.assertNotIn("AWS_ACCESS_KEY_ID", text)
        self.assertNotIn("AWS_SECRET_ACCESS_KEY", text)
        self.assertNotIn("api.openai.com", text)

    def test_images_are_digest_pinned_and_batch_processor_is_migrated(self):
        compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        collector = (ROOT / "collector/otel-collector-config.yaml").read_text(encoding="utf-8")
        self.assertIn("otel/opentelemetry-collector-contrib@sha256:f563e1c93442c64c14b6922c9ec92ef611b74af509987e17014e685d64f2b8d0", compose)
        self.assertIn("prom/prometheus@sha256:a6f2ddb4d32d78318cb4b13444db5bc15121785be19b74599ae1067a9a20761c", compose)
        self.assertIn("grafana/grafana@sha256:5733544633c2af3000acf7cb689848aaa9a87f8562d15e3f27b3f0f1341263a7", compose)
        self.assertIn("sending_queue:", collector)
        self.assertIn("flush_timeout: 200ms", collector)
        self.assertNotIn("processors: [batch]", collector)
        self.assertIn("exporters: [prometheus, debug]", collector)


if __name__ == "__main__":
    unittest.main()
