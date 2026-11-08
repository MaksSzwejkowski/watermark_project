
import json
import subprocess
import sys
from pathlib import Path


PYTHON = sys.executable
WORKER = Path(__file__).with_name("audiowmark_worker.py")


def run_worker(command):
    """
    Uruchamia worker jako osobny proces.
    Odczytuje stdout i zamienia JSON na słownik.
    Zwraca: dict
    """
    try:
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True
        )

    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            exc.stderr.strip() or str(exc)
        ) from exc

    return json.loads(process.stdout)


def embed(input_path, output_path, message_bits):
    """
    Uruchamia osadzanie watermarku.
    Zwraca: dict
    """
    command = [
        PYTHON,
        str(WORKER),
        "embed",
        "--input",
        str(Path(input_path).resolve()),
        "--output",
        str(Path(output_path).resolve()),
        "--bits",
        message_bits
    ]

    return run_worker(command)


def detect(input_path):
    """
    Uruchamia detekcję watermarku.
    Zwraca: dict
    """
    command = [
        PYTHON,
        str(WORKER),
        "detect",
        "--input",
        str(Path(input_path).resolve())
    ]

    return run_worker(command)
