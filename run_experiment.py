"""Configuration and setup for IONOSPHERE BLINDSPOT experiments."""

from pathlib import Path
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent


def load_config(config_path=None):
    """Load experiment settings from YAML."""
    if config_path is None:
        config_path = PROJECT_ROOT / "configs" / "experiment.yaml"

    config_path = Path(config_path)

    if not config_path.is_absolute():
        config_path = PROJECT_ROOT / config_path

    if not config_path.is_file():
        raise FileNotFoundError(f"Configuration not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Configuration must be a YAML mapping.")

    return config


def prepare_output_directories(config):
    """Create configured output directories."""
    for key in ("figures", "results"):
        directory = config.get("output", {}).get(key)

        if directory:
            path = Path(directory)
            if not path.is_absolute():
                path = PROJECT_ROOT / path
            path.mkdir(parents=True, exist_ok=True)


if __name__ == "__main__":
    settings = load_config()
    prepare_output_directories(settings)
    print("Experiment configuration loaded successfully.")
    print("Project:", settings["project"]["name"])
