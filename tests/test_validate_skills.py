import tempfile
import unittest
from pathlib import Path

from scripts.validate_skills import validate_repo, validate_skill


class SkillValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.skill = self.root / "example" / "SKILL.md"
        self.skill.parent.mkdir()

    def write_skill(self, frontmatter, body="# Instructions\n"):
        self.skill.write_text(
            f"---\n{frontmatter}\n---\n{body}", encoding="utf-8"
        )

    def test_valid_skill_and_catalog(self):
        self.write_skill("name: example\ndescription: >-\n  Example task")
        (self.root / "README.md").write_text(
            "[example](./example/SKILL.md)", encoding="utf-8"
        )
        self.assertEqual(validate_repo(self.root), [])

    def test_rejects_duplicate_yaml_keys(self):
        self.write_skill("name: example\nname: other\ndescription: Example")
        self.assertTrue(any("duplicate key" in e for e in validate_skill(self.skill)))

    def test_rejects_mismatched_name_and_empty_body(self):
        self.write_skill("name: other\ndescription: Example", body="  \n")
        errors = validate_skill(self.skill)
        self.assertTrue(any("match folder" in e for e in errors))
        self.assertTrue(any("body is empty" in e for e in errors))

    def test_rejects_missing_and_broken_catalog_entries(self):
        self.write_skill("name: example\ndescription: Example")
        (self.root / "README.md").write_text(
            "[missing](./missing/SKILL.md)", encoding="utf-8"
        )
        errors = validate_repo(self.root)
        self.assertTrue(any("missing link" in e for e in errors))
        self.assertTrue(any("missing ./missing" in e for e in errors))

    def test_rejects_invalid_frontmatter(self):
        self.skill.write_text("---\nname: [\n---\nBody\n", encoding="utf-8")
        self.assertTrue(any("invalid YAML" in e for e in validate_skill(self.skill)))


if __name__ == "__main__":
    unittest.main()
