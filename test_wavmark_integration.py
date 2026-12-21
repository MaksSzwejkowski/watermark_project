
from pathlib import Path
from tempfile import TemporaryDirectory

from adapters.wavmark_adapter import embed, detect


INPUT = Path(__file__).with_name("test.wav")
MESSAGE = "1011001110001111"


def test_wavmark():
    with TemporaryDirectory() as temp_dir:
        output = Path(temp_dir) / "marked.wav"

        print("Osadzanie watermarku")
        embed(INPUT, output, MESSAGE)

        print("Detekcja watermarku")
        result = detect(output)
        received = result["detected_bits"]

        if received is None:
            raise AssertionError("Nie wykryto watermarku")

        if len(received) != len(MESSAGE):
            raise AssertionError("Niezgodna długość wiadomości")

        errors = sum(a != b for a, b in zip(MESSAGE, received))
        ber = errors / len(MESSAGE)

        print("Wiadomość wysłana:", MESSAGE)
        print("Wiadomość odebrana:", received)
        print("Błędne bity:", errors)
        print("BER:", ber)

        if errors != 0:
            raise AssertionError(f"BER = {ber}")

        print("Wykryto watermark")

if __name__ == "__main__":
    test_wavmark()
