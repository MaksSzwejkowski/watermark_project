
import argparse
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
import wavmark


SAMPLE_RATE = 16000
DURATION = 4.0
MESSAGE_LENGTH = 16


def load_audio(input_path):
    path = Path(input_path)

    if not path.is_file():
        raise FileNotFoundError(f"Nie znaleziono pliku: {path}")

    audio, sr = librosa.load(
        str(path),
        sr=SAMPLE_RATE,
        mono=True,
        duration=DURATION
    )

    if len(audio) < int(DURATION * SAMPLE_RATE):
        raise ValueError("Nagranie musi mieć co najmniej 4 sekundy.")

    return audio, sr


def load_model():
    return wavmark.load_model().to("cpu").eval()


def embed(input_path, output_path, message_bits):
    if len(message_bits) != MESSAGE_LENGTH or any(
        bit not in "01" for bit in message_bits
    ):
        raise ValueError("WavMark wymaga 16 bitów (0 i 1).")

    output = Path(output_path)

    if output.exists():
        raise FileExistsError(f"Plik już istnieje: {output}")

    audio, sr = load_audio(input_path)
    message = np.array([int(bit) for bit in message_bits])

    with redirect_stdout(sys.stderr), torch.no_grad():
        model = load_model()
        marked, _ = wavmark.encode_watermark(
            model, audio, message, show_progress=False
        )

    marked = np.asarray(marked)

    sf.write(
        str(output),
        np.clip(marked, -1, 1),
        sr,
        subtype="PCM_16"
    )

    return {
        "operation": "embed",
        "output_path": str(output),
        "sample_rate": sr,
        "message_bits": message_bits
    }


def detect(input_path):
    audio, sr = load_audio(input_path)

    with redirect_stdout(sys.stderr), torch.no_grad():
        model = load_model()
        decoded, _ = wavmark.decode_watermark(
            model, audio, show_progress=False
        )

    bits = None
    if decoded is not None:
        bits = "".join(
            str(int(bit)) for bit in np.asarray(decoded).flatten()
        )

    return {
        "operation": "detect",
        "detected_bits": bits,
        "sample_rate": sr
    }


def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="operation", required=True)

    embed_parser = subparsers.add_parser("embed")
    embed_parser.add_argument("--input", required=True)
    embed_parser.add_argument("--output", required=True)
    embed_parser.add_argument("--bits", required=True)

    detect_parser = subparsers.add_parser("detect")
    detect_parser.add_argument("--input", required=True)

    args = parser.parse_args()

    try:
        if args.operation == "embed":
            result = embed(args.input, args.output, args.bits)
        else:
            result = detect(args.input)

        print(json.dumps(result))

    except Exception as exc:
        print(f"Błąd: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
