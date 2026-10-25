import argparse
import json
import sys
import torchaudio
import torch
from pathlib import Path
from audioseal import AudioSeal

SAMPLE_RATE = 16000
DURATION = 4.0
MESSAGE_LENGTH = 16


class wav:
    """Small concrete WAV adapter used by the AudioSeal worker."""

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
    # 1. Wczytanie nagrania
    audio, sr = wav.load(input_path)

    # Sprawdzenie długości i liczby kanałów
    if audio.shape[-1] < int(sr * DURATION):
        raise ValueError("Nagranie musi mieć co najmniej 4 sekundy")

    if audio.shape[0] != 1:
        raise ValueError("Na razie obsługujemy tylko nagrania mono")

    # 2. Wybranie pierwszych 4 sekund
    audio = audio[:, :int(sr * DURATION)]

    # 3. Resampling do 16 kHz
    audio = torchaudio.functional.resample(audio, sr, SAMPLE_RATE)

    # 4. Dodanie wymiaru batch
    audio = audio.unsqueeze(0)

    return audio, SAMPLE_RATE


def load_generator():
    gen = AudioSeal.load_generator("audioseal_wm_16bits").eval()
    return gen


def load_detector():
    dec = AudioSeal.load_detector("audioseal_detector_16bits").eval()
    return dec


def embed(input_path, output_path, message_bits):

    # 1. Walidacja wiadomości
    if len(message_bits) != MESSAGE_LENGTH:
        raise ValueError("Wiadomość musi mieć 16 bitów")

    if not all(bit in "01" for bit in message_bits):
        raise ValueError("Wiadomość może zawierać wyłącznie 0 i 1")

    # 2. Sprawdzenie pliku wynikowego
    output = Path(output_path)

    if output.exists():
        raise FileExistsError(f"Plik już istnieje: {output}")

    # 3. Wczytanie nagrania
    wav, sr = load_audio(input_path)

    # 4. Przygotowanie wiadomości jako tensora
    message = torch.tensor(
        [[int(bit) for bit in message_bits]],
        dtype=torch.long
    )

    # 5. Załadowanie generatora
    generator = load_generator()

    # 6. Wygenerowanie i osadzenie watermarku
    with torch.no_grad():
        watermark = generator.get_watermark(
            wav,
            sample_rate=sr,
            message=message
        )

        marked = wav + watermark

    # 7. Przygotowanie do zapisu WAV
    audio_to_save = marked.squeeze(0).clamp(-1, 1)

    # 8. Zapis WAV PCM16
    torchaudio.save(
    str(output),
    audio_to_save,
    sr,
    encoding="PCM_S",
    bits_per_sample=16
    )
    # 9. Zwrócenie informacji o wyniku
    return {
        "operation": "embed",
        "output_path": str(output.resolve()),
        "sample_rate": sr,
        "message_bits": message_bits
    }


def detect(input_path):
    # 1. Wczytaj nagranie
    wav, sr = load_audio(input_path)

    # 2. Załaduj detektor
    detector = load_detector()

    # 3. W bloku torch.no_grad() wykonaj detekcję
    with torch.no_grad():
        score, decoded = detector.detect_watermark(
            wav,
            sample_rate=sr
        )

    # 4. Zamień odczytane bity na ciąg znaków
    decoded = decoded.detach().cpu().reshape(-1)
    if decoded.numel() != MESSAGE_LENGTH:
        raise ValueError("Niepoprawna liczba odczytanych bitów")

    bits = "".join(
        "1" if bit >= 0.5 else "0"
        for bit in decoded[:MESSAGE_LENGTH]
    )

    if torch.is_tensor(score):
        score = score.detach().cpu().item()

    # 5. Zwróć wynik
    return {
        "operation": "detect",
        "detected_bits": bits,
        "score": score,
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