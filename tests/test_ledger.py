"""Tests for wide-sweep's candidate ledger and skill packaging.

Run with: python3 -m unittest discover -s tests -v
No third-party dependencies.
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER_PY = ROOT / "skills" / "product-research" / "scripts" / "ledger.py"

spec = importlib.util.spec_from_file_location("ledger", LEDGER_PY)
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)


def make_candidate(model, brand, price=None, scenarios=(), round_no=1):
    return {
        "model": model,
        "brand": brand,
        "price": price,
        "scenario": list(scenarios),
        "sources": ["https://example.com"],
        "notes": "",
        "round": round_no,
    }


class BandsTest(unittest.TestCase):
    def test_bands_cover_budget(self):
        bands = ledger.make_bands(300, 3500, 5)
        self.assertEqual(len(bands), 5)
        self.assertEqual(bands[0]["min"], 300)
        self.assertEqual(bands[-1]["max"], 3500)
        for price in (300, 800, 2000, 3500):
            self.assertTrue(any(b["min"] <= price <= b["max"] for b in bands))

    def test_band_of_clamps_outliers(self):
        bands = ledger.make_bands(300, 3000, 4)
        self.assertEqual(ledger.band_of(2999, bands), bands[-1]["label"])
        self.assertEqual(ledger.band_of(299, bands), bands[0]["label"])


class DedupeTest(unittest.TestCase):
    def test_model_key_strips_brand_prefix(self):
        self.assertEqual(
            ledger.model_key("Sony", "Sony WH-1000XM6"),
            ledger.model_key("Sony", "WH-1000XM6"),
        )

    def test_model_key_keeps_distinct_models(self):
        self.assertNotEqual(
            ledger.model_key("Sony", "WH-1000XM5"),
            ledger.model_key("Sony", "WH-1000XM6"),
        )


class SaturationTest(unittest.TestCase):
    def build_ledger(self):
        bank = ledger.MODES["quick"]
        bands = ledger.make_bands(300, 3000, 5)
        brands = ["Sony", "Bose", "Apple", "Sennheiser", "Edifier"]

        candidates = []
        for i in range(bank["models"]):
            candidates.append({
                "model": f"M{i}",
                "brand": brands[i % len(brands)],
                "price": 300 + (i * 200) % 2700,
                "band": bands[i % len(bands)]["label"],
                "scenario": ["通勤", "降噪"],
                "sources": ["https://example.com"],
                "round": 1,
            })

        candidates.append(make_candidate("Late-1", "Sony", 999, ["通勤"], 2))
        candidates.append(make_candidate("Late-2", "Bose", 999, ["通勤"], 3))

        total = len(candidates)
        rounds = [
            {"n": 1, "added": total - 2, "total": total - 2},
            {"n": 2, "added": 1, "total": total - 1},
            {"n": 3, "added": 1, "total": total},
        ]
        return {
            "category": "测试",
            "mode": "quick",
            "bands": bands,
            "scenarios": ["通勤", "降噪"],
            "brands": brands,
            "rounds": rounds,
            "candidates": candidates,
        }

    def test_not_saturated_without_enough_models(self):
        data = self.build_ledger()
        data["candidates"] = data["candidates"][:3]
        self.assertFalse(ledger.coverage(data)["saturated"])

    def test_saturated_when_all_checks_pass(self):
        self.assertTrue(ledger.coverage(self.build_ledger())["saturated"])

    def test_marginal_growth_blocks_saturation(self):
        data = self.build_ledger()
        data["rounds"][-1]["added"] = 10
        data["rounds"][-1]["total"] = len(data["candidates"]) + 10
        self.assertFalse(ledger.coverage(data)["checks"]["marginal"])


class CliTest(unittest.TestCase):
    def test_init_add_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger_path = Path(tmp) / "ledger.json"
            batch_path = Path(tmp) / "batch.json"

            batch = [
                {"model": "A", "brand": "X", "price": 500, "scenario": ["通勤"]},
                {"model": "B", "brand": "Y", "price": 900, "scenario": ["通勤"]},
            ]
            batch_path.write_text(json.dumps(batch), encoding="utf-8")

            def run(*args):
                return subprocess.run(
                    [sys.executable, str(LEDGER_PY), *args],
                    capture_output=True, text=True, check=True,
                )

            run("init", "--file", str(ledger_path), "--category", "测试",
                "--mode", "quick", "--budget", "100-2000")
            out = run("add", "--file", str(ledger_path), "--batch", str(batch_path)).stdout
            self.assertIn("+2 new", out)

            report = run("report", "--file", str(ledger_path)).stdout
            self.assertIn("NOT SATURATED", report)

            gaps = run("gaps", "--file", str(ledger_path)).stdout
            self.assertIn("建议下一轮 query", gaps)


class SkillPackagingTest(unittest.TestCase):
    def test_skill_frontmatter(self):
        skill_files = list((ROOT / "skills").rglob("SKILL.md"))
        self.assertGreaterEqual(len(skill_files), 2)
        for path in skill_files:
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---"), path)
            frontmatter = text.split("---", 2)[1]
            self.assertIn("name:", frontmatter, path)
            self.assertIn("description:", frontmatter, path)

    def test_prompt_for_ai_exists(self):
        prompt = ROOT / "prompt-for-ai.md"
        self.assertTrue(prompt.is_file())
        self.assertGreater(len(prompt.read_text(encoding="utf-8")), 1000)


if __name__ == "__main__":
    unittest.main()
