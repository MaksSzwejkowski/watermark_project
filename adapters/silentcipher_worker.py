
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
SAMPLE_RATE = 44100
BLOCK_SECONDS = 6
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
    audio, samplerate = sf.read(input_path, dtype="float32", always_2d=True)
    if audio.size == 0 or not np.isfinite(audio).all():
        raise ValueError("Nagranie musi zawierać poprawne próbki.")
    working = librosa.resample(
        audio, orig_sr=samplerate, target_sr=SAMPLE_RATE, axis=0
    )
    return audio, samplerate, working


def load_model():
    return silentcipher.get_model(model_type=MODEL_TYPE, device="cpu")


def block_slices(sample_count, hop_length):
    frame_count = (sample_count + hop_length - 1) // hop_length
    max_frames = max(1, BLOCK_SECONDS * SAMPLE_RATE // hop_length)
    block_count = (frame_count + max_frames - 1) // max_frames

    for index in range(block_count):
        start = (index * frame_count // block_count) * hop_length
        stop = ((index + 1) * frame_count // block_count) * hop_length
        yield slice(start, min(stop, sample_count))


def embed(input_path, output_path, message_bits):
    output = Path(output_path)
    if output.exists():
        raise FileExistsError(f"Plik już istnieje: {output}")

    message = bits_to_bytes(message_bits)
    audio, samplerate, working = load_audio(input_path)
    watermark = np.zeros_like(working)
    active = np.flatnonzero(np.any(working, axis=0))

    if active.size:
        with redirect_stdout(sys.stderr):
            model = load_model()
            for block in block_slices(len(working), model.config.HOP_LENGTH):
                for channel in active:
                    signal = working[block, channel]
                    if not np.any(signal):
                        continue
                    marked, _ = model.encode_wav(
                        signal, SAMPLE_RATE, message, calc_sdr=False
                    )
                    delta = marked - signal
                    fade = min(SAMPLE_RATE // 100, len(delta) // 2)
                    if fade:
                        ramp = np.linspace(0, 1, fade, dtype=delta.dtype)
                        if block.start:
                            delta[:fade] *= ramp
                        if block.stop < len(working):
                            delta[-fade:] *= ramp[::-1]
                    watermark[block, channel] = delta

    signal_energy = np.sum(working ** 2, dtype=np.float64)
    watermark_energy = np.sum(watermark ** 2, dtype=np.float64)
    sdr = None
    if signal_energy > 0 and watermark_energy > 0:
        sdr = 10 * math.log10(signal_energy / watermark_energy)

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
        "output_path": str(output.resolve()),
        "sample_rate": samplerate,
        "message_bits": message_bits,
        "sdr": sdr,
    }


def detect(input_path):
    _, samplerate, working = load_audio(input_path)
    active = np.flatnonzero(np.any(working, axis=0))
    votes = {}

    if active.size:
        with redirect_stdout(sys.stderr):
            model = load_model()
            for block in block_slices(len(working), model.config.HOP_LENGTH):
                for channel in active:
                    signal = working[block, channel]
                    if not np.any(signal):
                        continue
                    result = model.decode_wav(
                        signal, SAMPLE_RATE, phase_shift_decoding=False
                    )
                    if not result["status"] or not result.get("messages"):
                        continue
                    try:
                        bits = bytes_to_bits(result["messages"][0])
                    except (ValueError, TypeError):
                        continue

                    values = result.get("confidences")
                    score = float(values[0]) if values is not None and len(values) else None
                    if score is not None and not math.isfinite(score):
                        score = None
                    votes.setdefault(bits, []).append(score)

    def mean_confidence(scores):
        valid = [score for score in scores if score is not None]
        return sum(valid) / len(valid) if valid else None

    detected_bits = None
    confidence = None
    if votes:
        def rank(bits):
            score = mean_confidence(votes[bits])
            return len(votes[bits]), score if score is not None else -math.inf

        detected_bits = max(votes, key=rank)
        confidence = mean_confidence(votes[detected_bits])

    return {
        "operation": "detect",
        "detected_bits": detected_bits,
        "status": detected_bits is not None,
        "confidence": confidence,
        "sample_rate": samplerate,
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
