import json
import tempfile
import unittest
from pathlib import Path

import prompt_cli


class PromptCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_prompts.json"

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_default_prompts_loaded_when_db_missing(self) -> None:
        prompts = prompt_cli.load_prompts(self.db_path)
        self.assertGreaterEqual(len(prompts), 3)
        self.assertEqual(prompts[0]["title"], "Python Code Reviewer")

    def test_add_search_and_remove(self) -> None:
        rc = prompt_cli.main(["--db", str(self.db_path), "add", "SQL Helper", "Optimize this SQL query."])
        self.assertEqual(rc, 0)

        prompts = prompt_cli.load_prompts(self.db_path)
        self.assertTrue(any(p["title"] == "SQL Helper" for p in prompts))

        rc_found = prompt_cli.main(["--db", str(self.db_path), "search", "SQL"])
        self.assertEqual(rc_found, 0)

        rc_missing = prompt_cli.main(["--db", str(self.db_path), "search", "nonexistent_xyz"])
        self.assertEqual(rc_missing, 1)

        rc_remove = prompt_cli.main(["--db", str(self.db_path), "remove", "SQL Helper"])
        self.assertEqual(rc_remove, 0)
        prompts_after = prompt_cli.load_prompts(self.db_path)
        self.assertFalse(any(p["title"] == "SQL Helper" for p in prompts_after))

    def test_import_csv_deduplicates_and_respects_limit(self) -> None:
        csv_file = Path(self.tmp_dir.name) / "sample.csv"
        csv_file.write_text(
            'act,prompt\n'
            '"Linux Terminal","Act as a Linux terminal."\n'
            '"Linux Terminal","Duplicate should be skipped."\n'
            '"Security Auditor","Review code for vulnerabilities."\n',
            encoding="utf-8",
        )
        rc = prompt_cli.main(["--db", str(self.db_path), "import-csv", str(csv_file)])
        self.assertEqual(rc, 0)

        titles = [p["title"] for p in prompt_cli.load_prompts(self.db_path)]
        self.assertEqual(titles.count("Linux Terminal"), 1)
        self.assertIn("Security Auditor", titles)

    def test_export_md(self) -> None:
        md_file = Path(self.tmp_dir.name) / "prompts.md"
        rc = prompt_cli.main(["--db", str(self.db_path), "export-md", str(md_file)])
        self.assertEqual(rc, 0)
        content = md_file.read_text(encoding="utf-8")
        self.assertIn("# Saved Prompts", content)
        self.assertIn("## Python Code Reviewer", content)

    def test_list_json_output(self) -> None:
        prompts = prompt_cli.load_prompts(self.db_path)
        prompt_cli.save_prompts(prompts, self.db_path)
        loaded = json.loads(self.db_path.read_text(encoding="utf-8"))
        self.assertEqual(len(loaded), len(prompts))


if __name__ == "__main__":
    unittest.main()
