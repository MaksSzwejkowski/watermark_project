
import argparse
import json
import math
import sys
from contextlib import redirect_stdout
from pathlib import Path

import librosa
import numpy as np
import silentcipher
import soundfile as sf


MESSAGE_LENGTH = 40
DURATION = 4.0
MODEL_TYPE = "44.1k"


def bits_to_bytes(message_bits):
    if len(message_bits) != MESSAGE_LENGTH:
        raise ValueError("Wiadomość musi mieć dokładnie 40 bitów.")

    if any(bit not in "01" for bit in message_bits):
        raise ValueError("Wiadomość może zawierać tylko 0 i 1.")

    message_bytes = []
    for i in range(0, MESSAGE_LENGTH, 8):
        fragment = message_bits[i:i + 8]
        message_bytes.append(int(fragment, 2))

    return message_bytes


def bytes_to_bits(message_bytes):
    if len(message_bytes) != MESSAGE_LENGTH // 8:
        raise ValueError("Wiadomość musi zawierać dokładnie 5 bajtów.")

    if any(
        not isinstance(byte, (int, np.integer)) or not 0 <= byte <= 255
        for byte in message_bytes
    ):
        raise ValueError("Bajty muszą być liczbami całkowitymi z zakresu 0–255.")

    fragments = []
    for byte in message_bytes:
        fragments.append(format(int(byte), "08b"))

    return "".join(fragments)


def load_audio(input_path):
    input_file = Path(input_path)

    if not input_file.is_file():
        raise FileNotFoundError(f"Nie znaleziono pliku: {input_file}")

    audio, sr = librosa.load(
        str(input_file),
        sr=None,
        mono=True,
        duration=DURATION
    )

    if len(audio) < int(sr * DURATION):
        raise ValueError("Nagranie musi mieć co najmniej 4 sekundy.")

    if not np.all(np.isfinite(audio)):
        raise ValueError("Nagranie zawiera niepoprawne próbki.")

    return audio, sr


def load_model():
    with redirect_stdout(sys.stderr):
        model = silentcipher.get_model(
            model_type=MODEL_TYPE,
            device="cpu"
        )

    return model


def embed(input_path, output_path, message_bits):
    input_file = Path(input_path)
    output_file = Path(output_path)

    if input_file.resolve() == output_file.resolve():
        raise ValueError("Plik wejściowy i wyjściowy są takie same.")

    if output_file.exists():
        raise FileExistsError(f"Plik już istnieje: {output_file}")

    message_bytes = bits_to_bytes(message_bits)
    audio, sr = load_audio(input_file)
    model = load_model()

    with redirect_stdout(sys.stderr):
        encoded, sdr = model.encode_wav(
            audio,
            sr,
            message_bytes
        )

    output_file.parent.mkdir(parents=True, exist_ok=True)

    sf.write(
        str(output_file),
        np.clip(encoded, -1.0, 1.0),
        sr,
        subtype="PCM_16",
        format="WAV"
    )

    sdr = float(sdr)

    if not math.isfinite(sdr):
        sdr = None

    return {
        "operation": "embed",
        "output_path": str(output_file.resolve()),
        "sample_rate": int(sr),
        "message_bits": message_bits,
        "sdr": sdr
    }


def detect(input_path):
    audio, sr = load_audio(input_path)
    model = load_model()

    with redirect_stdout(sys.stderr):
        result = model.decode_wav(
            audio,
            sr,
            phase_shift_decoding=False
        )

    status = bool(result["status"])
    messages = result.get("messages")
    confidences = result.get("confidences")

    detected_bits = None
    confidence = None

    if status and messages is not None and len(messages) > 0:
        try:
         detected_bits = bytes_to_bits(messages[0])
        except (ValueError, TypeError):
            detected_bits = None

    if confidences is not None and len(confidences) > 0:
        confidence = float(confidences[0])

        if not math.isfinite(confidence):
            confidence = None

    return {
        "operation": "detect",
        "detected_bits": detected_bits,
        "status": status,
        "confidence": confidence,
        "sample_rate": int(sr)
    }


def main():
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(
        dest="operation",
        required=True
    )

    embed_parser = subparsers.add_parser("embed")
    embed_parser.add_argument("--input", required=True)
    embed_parser.add_argument("--output", required=True)
    embed_parser.add_argument("--bits", required=True)

    detect_parser = subparsers.add_parser("detect")
    detect_parser.add_argument("--input", required=True)

    args = parser.parse_args()

    try:
        if args.operation == "embed":
            result = embed(
                args.input,
                args.output,
                args.bits
            )
        else:
            result = detect(args.input)

        print(json.dumps(result))

    except Exception as exc:
        print(f"Błąd: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
