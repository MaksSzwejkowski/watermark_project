import argparse
import json
import sys
import torchaudio
import torch
from pathlib import Path
from audioseal import AudioSeal
from contextlib import redirect_stdout

SAMPLE_RATE = 16000
MESSAGE_LENGTH = 16


class wav:
    @staticmethod
    def load(input_path):
        path = Path(input_path)
        if not path.is_file():
            raise FileNotFoundError(f"Nie znaleziono pliku: {path}")
        return torchaudio.load(str(path))

    @staticmethod
    def save(output_path, audio, sample_rate):
        output = Path(output_path)
        if output.exists():
            raise FileExistsError(f"Plik już istnieje: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        torchaudio.save(
            str(output),
            audio.clamp(-1, 1),
            sample_rate,
            encoding="PCM_S",
            bits_per_sample=16,
        )


def load_audio(input_path):
    audio, samplerate = wav.load(input_path)
    if audio.shape[-1] == 0 or not torch.isfinite(audio).all():
        raise ValueError("Nagranie musi zawierać poprawne próbki.")
    return audio, samplerate

def load_generator():
    gen = AudioSeal.load_generator("audioseal_wm_16bits").eval()
    return gen


def load_detector():
    dec = AudioSeal.load_detector("audioseal_detector_16bits").eval()
    return dec


def embed(input_path, output_path, message_bits):
    if len(message_bits) != MESSAGE_LENGTH or any(bit not in "01" for bit in message_bits):
        raise ValueError("AudioSeal wymaga 16 bitów (0 i 1).")

    output = Path(output_path)
    if output.exists():
        raise FileExistsError(f"Plik już istnieje: {output}")

    audio, input_rate = load_audio(input_path)
    active = audio.ne(0).any(dim=1)

    if active.any():
        with redirect_stdout(sys.stderr), torch.no_grad():
            generator = load_generator()
            working = torchaudio.functional.resample(
                audio[active], input_rate, SAMPLE_RATE
            )
            message = torch.tensor([int(bit) for bit in message_bits], dtype=torch.long)
            watermark = generator.get_watermark(
                working.unsqueeze(1), sample_rate=SAMPLE_RATE, message=message
            ).squeeze(1)
            watermark = torchaudio.functional.resample(
                watermark, SAMPLE_RATE, input_rate
            )
            audio[active] = audio[active] + watermark[..., :audio.shape[-1]]

    wav.save(output, audio, input_rate)
    return {
        "operation": "embed",
        "output_path": str(output.resolve()),
        "sample_rate": input_rate,
        "message_bits": message_bits,
    }


def detect(input_path):
    audio, input_rate = load_audio(input_path)
    active = audio.ne(0).any(dim=1)
    bits = None
    score = None

    if active.any():
        with redirect_stdout(sys.stderr), torch.no_grad():
            detector = load_detector()
            working = torchaudio.functional.resample(
                audio[active], input_rate, SAMPLE_RATE
            )
            scores, decoded = detector.detect_watermark(
                working.unsqueeze(1), sample_rate=SAMPLE_RATE
            )

        channel = int(scores.argmax().item())
        score = scores[channel].item()
        decoded_bits = decoded[channel].tolist()
        if len(decoded_bits) != MESSAGE_LENGTH:
            raise ValueError("Niepoprawna liczba odczytanych bitów.")
        bits = "".join(str(int(bit)) for bit in decoded_bits)

    return {
        "operation": "detect",
        "detected_bits": bits,
        "score": score,
        "sample_rate": input_rate,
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