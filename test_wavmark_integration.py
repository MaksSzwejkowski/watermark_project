
from pathlib import Path
from tempfile import TemporaryDirectory

from adapters.wavmark_adapter import embed, detect


INPUT = Path("/home/vboxuser/audioseal/moja_pogadanka.wav")
MESSAGE = "1011001110001111"


def test_wavmark():
    with TemporaryDirectory() as temp_dir:
        output = Path(temp_dir) / "marked.wav"

        # 1. Osadzanie watermarku
        print("Osadzanie watermarku")
        embed(INPUT, output, MESSAGE)

        # 2. Detekcja watermarku
        print("Detekcja watermarku")
        result = detect(output)
        received = result["detected_bits"]

        # 3. Sprawdzenie wyniku detekcji
        if received is None:
            raise AssertionError("Nie wykryto watermarku")

        if len(received) != len(MESSAGE):
            raise AssertionError("Niezgodna długość wiadomości")

        # 4. Obliczenie BER
        errors = sum(a != b for a, b in zip(MESSAGE, received))
        ber = errors / len(MESSAGE)

        print("Wiadomość wysłana:", MESSAGE)
        print("Wiadomość odebrana:", received)
        print("Błędne bity:", errors)
        print("BER:", ber)

        if errors != 0:
            raise AssertionError(f"BER = {ber}")

        print("Wykryto watermark")

'''
Raczej nie będzie potrzebne w przyszłości 
if __name__ == "__main__":
    test_wavmark()
'''