
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

from adapters.silentcipher_adapter import embed, detect


INPUT = Path("/home/vboxuser/audioseal/moja_pogadanka.wav")
MESSAGE = "0111101111101010011011111101111000001011"
DURATION = 4.0


def test_silentcipher():
    if not INPUT.is_file():
        raise FileNotFoundError(f"Nie znaleziono pliku: {INPUT}")

    with TemporaryDirectory() as temp_dir:
        output = Path(temp_dir) / "marked.wav"

        # Osadzenie wiadomości
        print("Osadzanie watermarku...")

        embed_result = embed(INPUT, output, MESSAGE)

        assert output.is_file(), "Nie utworzono pliku wynikowego"

        # Sprawdzenie formatu WAV
        with wave.open(str(output), "rb") as audio:
            assert audio.getnchannels() == 1
            assert audio.getsampwidth() == 2
            assert audio.getframerate() == embed_result["sample_rate"]
            assert audio.getnframes() == int(
                DURATION * audio.getframerate()
            )

        print("Format WAV PCM16: OK")

        # Detekcja oznaczonego nagrania
        marked_result = detect(output)
        received = marked_result["detected_bits"]

        assert marked_result["status"], "Nie wykryto watermarku"
        assert received is not None, "Nie odczytano wiadomości"
        assert len(received) == len(MESSAGE)

        errors = sum(
            a != b for a, b in zip(MESSAGE, received)
        )

        ber = errors / len(MESSAGE)

        print("Wiadomość wysłana:", MESSAGE)
        print("Wiadomość odebrana:", received)
        print("Błędne bity:", errors)
        print("BER:", ber)
        print("Confidence oznaczonego:", marked_result["confidence"])
        print("SDR:", embed_result["sdr"])

        assert ber == 0, f"Niepoprawny odczyt: BER = {ber}"

        # Test na oryginalnym, nieoznakowanym nagraniu
        original_result = detect(INPUT)

        print("Status oryginału:", original_result["status"])
        print("Confidence oryginału:", original_result["confidence"])
        print("Wiadomość z oryginału:", original_result["detected_bits"])

        print("TEST SILENTCIPHER ZALICZONY (embed/detect, BER = 0)")


if __name__ == "__main__":
    test_silentcipher()
