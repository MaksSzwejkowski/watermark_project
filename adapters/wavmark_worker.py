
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
BLOCK_SAMPLES = 17600
MESSAGE_LENGTH = 16


def load_audio(input_path):
    audio, samplerate = sf.read(input_path, dtype="float32", always_2d=True)
    if audio.size == 0 or not np.isfinite(audio).all():
        raise ValueError("Nagranie musi zawierać poprawne próbki.")
    working = librosa.resample(
        audio, orig_sr=samplerate, target_sr=SAMPLE_RATE, axis=0
    )
    return audio, samplerate, working


def embed(input_path, output_path, message_bits):
    if len(message_bits) != MESSAGE_LENGTH or any(bit not in "01" for bit in message_bits):
        raise ValueError("WavMark wymaga 16 bitów (0 i 1).")

    output = Path(output_path)
    if output.exists():
        raise FileExistsError(f"Plik już istnieje: {output}")

    audio, samplerate, working = load_audio(input_path)
    if len(working) < BLOCK_SAMPLES:
        raise ValueError("WavMark potrzebuje co najmniej 1,1 s do osadzenia wiadomości.")

    message = np.array([int(bit) for bit in message_bits])
    watermark = np.zeros_like(working)
    active = np.flatnonzero(np.any(working, axis=0))

    if active.size:
        with redirect_stdout(sys.stderr), torch.no_grad():
            model = wavmark.load_model().to("cpu").eval()
            for channel in active:
                signal = working[:, channel]
                marked, _ = wavmark.encode_watermark(
                    model, signal, message, show_progress=False
                )
                watermark[:, channel] = marked - signal

    watermark = librosa.resample(
        watermark, orig_sr=SAMPLE_RATE, target_sr=samplerate, axis=0
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(
        output,
        np.clip(audio + watermark[:len(audio)], -1, 1),
        samplerate,
        subtype="PCM_16",
    )
    return {
        "operation": "embed",
        "output_path": str(output),
        "sample_rate": samplerate,
        "message_bits": message_bits,
    }


def decode_channel(model, signal):
    complete_blocks = len(signal) // BLOCK_SAMPLES

    if complete_blocks >= 3:
        candidates = []
        matches = 0
        block_indices = (0, complete_blocks // 2, complete_blocks - 1)
        for block_index in block_indices:
            start = block_index * BLOCK_SAMPLES
            window = signal[start:start + BLOCK_SAMPLES]
            decoded, info = wavmark.decode_watermark(
                model, window, show_progress=False
            )
            if decoded is not None:
                candidates.append(tuple(np.asarray(decoded).flatten()))
                matches += len(info["results"])

        if len(candidates) >= 2 and len(set(candidates)) == 1:
            return candidates[0], matches

    decoded, info = wavmark.decode_watermark(model, signal, show_progress=False)
    return decoded, len(info["results"])


def detect(input_path):
    _, samplerate, working = load_audio(input_path)
    active = np.flatnonzero(np.any(working, axis=0))
    bits = None
    best_matches = 0

    if len(working) >= SAMPLE_RATE and active.size:
        with redirect_stdout(sys.stderr), torch.no_grad():
            model = wavmark.load_model().to("cpu").eval()
            for channel in active:
                decoded, matches = decode_channel(model, working[:, channel])
                if decoded is not None and matches > best_matches:
                    best_matches = matches
                    bits = "".join(str(int(bit)) for bit in np.asarray(decoded).flatten())

    return {
        "operation": "detect",
        "detected_bits": bits,
        "sample_rate": samplerate,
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
