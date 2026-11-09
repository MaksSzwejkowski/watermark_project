
from pathlib import Path
from tempfile import TemporaryDirectory
import secrets

import soundfile as sf

from adapters import (
    audioseal_adapter,
    wavmark_adapter,
    silentcipher_adapter,
    audiowmark_adapter,
)


# Konfiguracja algorytmów

ALGORITHMS = {
    "audioseal": {"message_length": 16},
    "wavmark": {"message_length": 16},
    "silentcipher": {"message_length": 40},
    "audiowmark": {"message_length": 128},
}

ADAPTERS = {
    "audioseal": audioseal_adapter,
    "wavmark": wavmark_adapter,
    "silentcipher": silentcipher_adapter,
    "audiowmark": audiowmark_adapter,
}


# Funkcje pomocnicze

def get_algorithm_info(algorithm_name):
    if algorithm_name not in ALGORITHMS:
        raise ValueError(f"Nieznany algorytm: {algorithm_name}")

    return ALGORITHMS[algorithm_name]


def get_adapter(algorithm_name):
    if algorithm_name not in ADAPTERS:
        raise ValueError(f"Nieznany adapter: {algorithm_name}")

    return ADAPTERS[algorithm_name]


def generate_message(algorithm_name):
    length = get_algorithm_info(algorithm_name)["message_length"]
    bits = []

    for _ in range(length):
        bit = str(secrets.randbelow(2))
        bits.append(bit)

    return "".join(bits)


def validate_message(algorithm_name, message_bits):
    length = get_algorithm_info(algorithm_name)["message_length"]

    if not isinstance(message_bits, str):
        raise ValueError("Wiadomość musi być napisem.")

    if len(message_bits) != length:
        raise ValueError("Niepoprawna długość wiadomości.")

    if any(bit not in "01" for bit in message_bits):
        raise ValueError("Wiadomość może zawierać tylko 0 i 1.")


def get_audio_info(input_path):
    audio_path = Path(input_path)

    if not audio_path.is_file():
        raise FileNotFoundError(f"Brak pliku: {audio_path}")

    info = sf.info(audio_path)

    return {
        "sample_rate": info.samplerate,
        "channels": info.channels,
        "frames": info.frames,
        "duration": info.frames / info.samplerate
    }


# Watermarking

def embed_watermark(input_path, output_path, algorithm_name, message_bits=None):
    """Osadza watermark i zwraca wynik adaptera."""

    adapter = get_adapter(algorithm_name)

    if message_bits is None:
        message = generate_message(algorithm_name)
    else:
        message = message_bits

    validate_message(algorithm_name, message)

    embed_result = adapter.embed(input_path, output_path, message)
    return embed_result


def detect_watermark(audio_path, algorithm_name):
    """Wykonuje detekcję watermarku."""

    adapter = get_adapter(algorithm_name)
    detection_result = adapter.detect(audio_path)

    return detection_result


def normalize_detection(algorithm_name, detection_result, expected_bits=None):
    """Ujednolica wynik detekcji różnych algorytmów."""

    detected_bits = detection_result.get("detected_bits")

    if expected_bits is None:
        message_match = None
    else:
        message_match = detected_bits == expected_bits

    return {
        "algorithm": algorithm_name,
        "detected_bits": detected_bits,
        "message_match": message_match,
        "score": detection_result.get("score"),
        "status": detection_result.get("status"),
        "confidence": detection_result.get("confidence"),
        "sync_score": detection_result.get("sync_score"),
        "decode_error": detection_result.get("decode_error"),
        "raw_result": detection_result
    }


# Metryki

def calculate_ber(original_bits, detected_bits):
    """Oblicza Bit Error Rate. Zwraca None przy braku detekcji."""

    if detected_bits is None:
        return None

    if len(original_bits) != len(detected_bits):
        raise ValueError("Długości wiadomości są różne.")

    if len(original_bits) == 0:
        raise ValueError("Oryginalna wiadomość nie może być pusta.")

    errors = 0

    for original, detected in zip(original_bits, detected_bits):
        if original != detected:
            errors += 1

    return errors / len(original_bits)


# Główny silnik

def run_test(input_path, algorithm_name, message_bits=None):
    """Wykonuje pojedynczy test watermarkingu bez zniekształceń."""

    audio_info = get_audio_info(input_path)

    with TemporaryDirectory() as temp_dir:
        marked_path = Path(temp_dir) / "marked.wav"

        embed_result = embed_watermark(
            input_path,
            marked_path,
            algorithm_name,
            message_bits
        )

        detection_result = detect_watermark(
            marked_path,
            algorithm_name
        )

        original_bits = embed_result["message_bits"]
        detected_bits = detection_result.get("detected_bits")

        normalized_result = normalize_detection(
            algorithm_name,
            detection_result,
            original_bits
        )

        ber = calculate_ber(original_bits, detected_bits)

        return {
            "algorithm": algorithm_name,
            "audio_info": audio_info,
            "original_bits": original_bits,
            "detected_bits": detected_bits,
            "ber": ber,
            "score": detection_result.get("score"),
            "embed_result": embed_result,
            "detection_result": detection_result,
            "normalized_detection": normalized_result
        }


# Test integracyjny

if __name__ == "__main__":
    for algorithm_name in ALGORITHMS:

        result = run_test("test.wav", algorithm_name)
        detection = result["normalized_detection"]

        print(f"\nAlgorytm: {algorithm_name}")
        print("BER:", result["ber"])
        print("Message match:", detection["message_match"])
        print("Score:", detection["score"])
        print("Status:", detection["status"])

        negative_result = detect_watermark("test.wav", algorithm_name)

        negative = normalize_detection(
            algorithm_name,
            negative_result,
            result["original_bits"]
        )

        print("Oryginał - message match:", negative["message_match"])
