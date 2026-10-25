
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

from adapters.audioseal_adapter import embed, detect


INPUT = Path("/home/vboxuser/audioseal/moja_pogadanka.wav")
MESSAGE = "1011001110001111"


def test_audioseal():
    with TemporaryDirectory() as temp_dir:
        output = Path(temp_dir) / "marked.wav"

        # 1. Osadzenie wiadomości przez adapter
        print("Osadzanie watermarku...")
        embed(INPUT, output, MESSAGE)

        # 2. Sprawdzenie formatu pliku wynikowego
        with wave.open(str(output), "rb") as audio:
            assert audio.getframerate() == 16000
            assert audio.getnchannels() == 1
            assert audio.getsampwidth() == 2
            assert audio.getnframes() == 64000

        print("Format WAV PCM16: OK")

        # 3. Detekcja oznaczonego nagrania
        marked_result = detect(output)
        received = marked_result["detected_bits"]

        assert received == MESSAGE, "Odczytana wiadomość jest niepoprawna"

        errors = sum(a != b for a, b in zip(MESSAGE, received))
        ber = errors / len(MESSAGE)

        print("Wiadomość wysłana:", MESSAGE)
        print("Wiadomość odebrana:", received)
        print("BER:", ber)
        print("Score oznaczonego:", marked_result["score"])

        # 4. Test negatywny — oryginalne nagranie
        original_result = detect(INPUT)
        print("Score oryginału:", original_result["score"])

        assert marked_result["score"] > original_result["score"]

        print("TEST AUDIOSEAL ZALICZONY")


if __name__ == "__main__":
    test_audioseal()
