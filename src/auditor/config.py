from pathlib import Path

import yaml

DEFAULT_POLICY = Path(__file__).resolve().parents[2] / "config" / "policies.yaml"


def load_policy(path: Path | str = DEFAULT_POLICY) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))
