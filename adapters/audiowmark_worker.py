
import argparse
import json
import subprocess
import sys
import wave
import os
import shutil
from pathlib import Path

AUDIOWMARK = (
    os.environ.get("AUDIOWMARK_BIN")
    or shutil.which("audiowmark")
    or str(Path.home() / "audiowmark" / "src" / "audiowmark")
)

MESSAGE_LENGTH = 128



def bits_to_hex(message_bits):
    """
    Zamienia 128-bitową wiadomość na 32 znaki HEX.
    Zwraca: str
    """
    if len(message_bits) != MESSAGE_LENGTH:
        raise ValueError("Wiadomość musi mieć dokładnie 128 bitów.")

    if any(bit not in "01" for bit in message_bits):
        raise ValueError("Wiadomość może zawierać tylko 0 i 1.")

    number = int(message_bits, 2)
    hex_text = format(number, "032x")

    return hex_text


def hex_to_bits(message_hex):
    """
    Zamienia 32 znaki HEX na 128-bitową wiadomość.
    Zwraca: str
    """
    if len(message_hex) != 32:
        raise ValueError("Wiadomość musi mieć dokładnie 32 znaki HEX.")

    if any(char not in "0123456789abcdefABCDEF" for char in message_hex):
        raise ValueError("Wiadomość zawiera niepoprawne znaki HEX.")

    number = int(message_hex, 16)
    bits_text = format(number, "0128b")

    return bits_text


def get_audio_info(input_path):
    """
    Odczytuje parametry pliku WAV.
    Zwraca: dict
    """
    with wave.open(str(input_path), "rb") as audio:
        sr = audio.getframerate()
        channels = audio.getnchannels()
        duration = audio.getnframes() / sr

    return {
        "sample_rate": sr,
        "channels": channels,
        "duration": duration
    }


def run_audiowmark(command):
    """
    Uruchamia zewnętrzny program audiowmark.
    Zwraca: str (stdout programu)
    """
    try:
        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True
        )

    except FileNotFoundError as exc:
        raise RuntimeError(
            "Nie znaleziono programu audiowmark. "
            "Sprawdź jego instalację lub ścieżkę AUDIOWMARK."
        ) from exc

    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            exc.stderr.strip() or str(exc)
        ) from exc

    return process.stdout


def parse_detection_output(output_text):
    """
    Analizuje wynik audiowmark get.
    Zwraca listę wykrytych kandydatów.
    """
    candidates = []

    for line in output_text.splitlines():
        parts = line.split()

        if len(parts) < 5 or parts[0] != "pattern":
            continue

        message_hex = parts[2]

        if len(message_hex) != 32:
            continue

        if any(char not in "0123456789abcdefABCDEF" for char in message_hex):
            continue

        try:
            sync_score = float(parts[3])
            decode_error = float(parts[4])

        except ValueError:
            continue

        candidate = {
            "time": parts[1],
            "message_hex": message_hex,
            "sync_score": sync_score,
            "decode_error": decode_error,
            "block_type": parts[5] if len(parts) > 5 else None
        }

        candidates.append(candidate)

    return candidates


def embed(input_path, output_path, message_bits):
    """
    Osadza 128-bitową wiadomość w pliku WAV.
    Zwraca: dict
    """
    input_file = Path(input_path).resolve()
    output_file = Path(output_path).resolve()

    if not input_file.is_file():
        raise FileNotFoundError(f"Brak pliku: {input_file}")

    if input_file == output_file:
        raise ValueError(
            "Plik wejściowy i wyjściowy muszą być różne."
        )

    # Sprawdzenie pliku wejściowego
    get_audio_info(input_file)

    # Konwersja wiadomości na HEX
    message_hex = bits_to_hex(message_bits)

    # Przygotowanie folderu wyjściowego
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # Polecenie programu audiowmark
    command = [
        AUDIOWMARK,
        "add",
        str(input_file),
        str(output_file),
        message_hex
    ]

    # Wykonanie osadzania
    run_audiowmark(command)

    if not output_file.is_file():
        raise RuntimeError(
            "Audiowmark nie utworzył pliku wyjściowego."
        )

    # Odczyt parametrów nowego pliku
    output_wav = get_audio_info(output_file)

    return {
        "operation": "embed",
        "output_path": str(output_file),
        "message_bits": message_bits,
        "sample_rate": output_wav["sample_rate"],
        "channels": output_wav["channels"],
        "duration": output_wav["duration"]
    }


def detect(input_path):
    """
    Wykrywa watermark w pliku WAV.
    Zwraca: dict
    """
    input_file = Path(input_path).resolve()

    if not input_file.is_file():
        raise FileNotFoundError(f"Brak pliku: {input_file}")

    audio_info = get_audio_info(input_file)

    command = [
        AUDIOWMARK,
        "get",
        str(input_file)
    ]

    # Uruchomienie detekcji
    output_text = run_audiowmark(command)

    # Odczyt kandydatów
    candidates = parse_detection_output(output_text)

    detected_bits = None
    status = False
    sync_score = None
    decode_error = None

    if candidates:
        # Pierwszy kandydat z listy wyników
        candidate = candidates[0]

        detected_bits = hex_to_bits(candidate["message_hex"])
        sync_score = candidate["sync_score"]
        decode_error = candidate["decode_error"]

        status = True

    return {
        "operation": "detect",
        "detected_bits": detected_bits,
        "status": status,
        "sync_score": sync_score,
        "decode_error": decode_error,
        "candidates": candidates,
        "sample_rate": audio_info["sample_rate"],
        "channels": audio_info["channels"],
        "duration": audio_info["duration"]
    }


def main():
    """
    Obsługuje polecenia embed i detect.
    Wypisuje wynik JSON na stdout.
    Zwraca: 0 lub 1
    """
    parser = argparse.ArgumentParser(
        description="Worker algorytmu audiowmark"
    )

    subparsers = parser.add_subparsers(
        dest="operation",
        required=True
    )

    # Polecenie embed
    embed_parser = subparsers.add_parser("embed")

    embed_parser.add_argument("--input", required=True)
    embed_parser.add_argument("--output", required=True)
    embed_parser.add_argument("--bits", required=True)

    # Polecenie detect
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

        elif args.operation == "detect":
            result = detect(args.input)

        print(json.dumps(result, ensure_ascii=False))

        return 0

    except (OSError, ValueError, RuntimeError, wave.Error) as exc:
        print(f"Błąd: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
