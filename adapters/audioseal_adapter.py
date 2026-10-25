import json
import subprocess
from pathlib import Path



PYTHON = "/home/vboxuser/anaconda3/envs/projekt_audio1/bin/python"
WORKER = Path(__file__).with_name("audioseal_worker.py")


def detect(input_path):
    command = [
        PYTHON,
        str(WORKER),
        "detect",
        "--input",
        str(Path(input_path).resolve())
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True
    )

    return json.loads(result.stdout)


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

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True
    )

    return json.loads(result.stdout)
