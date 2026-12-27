from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "Data_and_Problem_Statement"


def data_file(filename: str) -> Path:
    return DATA_DIR / filename


def output_file(filename: str) -> Path:
    return PROJECT_ROOT / filename


def duckdb_path(path: Path) -> str:
    return str(path).replace("\\", "/").replace("'", "''")
