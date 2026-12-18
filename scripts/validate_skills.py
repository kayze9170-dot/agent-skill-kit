"""Validate standalone skill folders and their README catalog."""

import argparse
import re
import sys
from pathlib import Path

import yaml


class UniqueKeyLoader(yaml.SafeLoader):
    """Reject duplicate YAML keys instead of silently overriding them."""


def construct_mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, (str, int, float, bool, type(None))):
            raise yaml.constructor.ConstructorError(
                None, None, "unsupported mapping key", key_node.start_mark
            )
        if key in result:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate key: {key}", key_node.start_mark
            )
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping
)


def validate_skill(path):
    errors = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        return [f"{path}: {exc}"]
    if not lines or lines[0] != "---":
        return [f"{path}: missing opening YAML delimiter"]
    try:
        end = lines.index("---", 1)
    except ValueError:
        return [f"{path}: missing closing YAML delimiter"]
    try:
        metadata = yaml.load("\n".join(lines[1:end]), Loader=UniqueKeyLoader)
    except yaml.YAMLError as exc:
        return [f"{path}: invalid YAML: {exc}"]
    if not isinstance(metadata, dict):
        return [f"{path}: frontmatter must be a mapping"]
    name = metadata.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        errors.append(f"{path}: name must contain lowercase letters, digits and hyphens")
    elif len(name) > 64 or name != path.parent.name:
        errors.append(f"{path}: name must match folder and be at most 64 characters")
    description = metadata.get("description")
    if not isinstance(description, str) or not description.strip() or len(description) > 1024:
        errors.append(f"{path}: description must contain 1–1024 characters")
    if not any(line.strip() for line in lines[end + 1:]):
        errors.append(f"{path}: instruction body is empty")
    return errors


def validate_repo(root):
    skills = sorted(root.glob("*/SKILL.md"))
    if not skills:
        return ["No skill folders found"]
    errors = [error for path in skills for error in validate_skill(path)]
    try:
        readme = (root / "README.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return errors + [f"README.md: {exc}"]
    catalog = set(re.findall(r"\]\(\./([a-z0-9-]+)/SKILL\.md\)", readme))
    actual = {path.parent.name for path in skills}
    for name in sorted(actual - catalog):
        errors.append(f"README.md: missing link to ./{name}/SKILL.md")
    for name in sorted(catalog - actual):
        errors.append(f"README.md: link points to missing ./{name}/SKILL.md")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    errors = validate_repo(args.root.resolve())
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Validated {len(list(args.root.glob('*/SKILL.md')))} skills and README catalog.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
