from __future__ import annotations

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "build_negative_manifest.py"


class NegativeManifestTests(unittest.TestCase):
    def test_filters_target_phrase_and_rejects_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clips = root / "clips"
            clips.mkdir()
            (clips / "normal.mp3").write_bytes(b"audio-placeholder")
            (root / "outside.mp3").write_bytes(b"outside-placeholder")

            tsv = root / "validated.tsv"
            with tsv.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["path", "sentence"], delimiter="\t")
                writer.writeheader()
                writer.writerow({"path": "normal.mp3", "sentence": "Selamat pagi semuanya."})
                writer.writerow({"path": "normal.mp3", "sentence": "Hai JOKO"})
                writer.writerow({"path": "../outside.mp3", "sentence": "Kalimat di luar folder."})

            output = root / "manifest.csv"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(tsv), "--clips-dir", str(clips),
                 "--out", str(output), "--limit", "20"],
                check=False, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            with output.open("r", encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))

            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["transcript"], "Selamat pagi semuanya.")
            self.assertEqual(rows[0]["review_status"], "manual_review_required")
            self.assertIn("Unsafe paths skipped: 1", result.stdout)

    def test_empty_candidate_set_writes_header(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clips = root / "clips"
            clips.mkdir()
            tsv = root / "validated.tsv"
            tsv.write_text("path\tsentence\nclip.mp3\tHai JOKO\n", encoding="utf-8")
            output = root / "manifest.csv"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(tsv), "--clips-dir", str(clips),
                 "--out", str(output)],
                check=False, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.is_file())
            self.assertIn("Wrote 0 candidate row(s)", result.stdout)


if __name__ == "__main__":
    unittest.main()
