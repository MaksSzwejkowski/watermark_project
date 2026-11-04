
import json
import subprocess
from pathlib import Path


PYTHON = "/home/vboxuser/anaconda3/envs/projekt_audio5/bin/python"
WORKER = Path(__file__).with_name("silentcipher_worker.py")


def run_worker(command):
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
    command = [
        PYTHON,
        str(WORKER),
        "detect",
        "--input",
        str(Path(input_path).resolve())
    ]

    return run_worker(command)
