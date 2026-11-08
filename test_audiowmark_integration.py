
from pathlib import Path
from tempfile import TemporaryDirectory

from adapters.audiowmark_adapter import embed, detect


INPUT = Path("test.wav")
MESSAGE = "01" * 64


def test_audiowmark():
    if not INPUT.is_file():
        raise FileNotFoundError(f"Brak pliku: {INPUT}")

    with TemporaryDirectory() as temp_dir:
        output = Path(temp_dir) / "marked.wav"

        print("Osadzanie watermarku...")
        embed(INPUT, output, MESSAGE)

        assert output.is_file(), "Nie utworzono pliku"

        marked_result = detect(output)
        received = marked_result["detected_bits"]

        assert received is not None
        assert len(received) == len(MESSAGE)

        errors = sum(a != b for a, b in zip(MESSAGE, received))
        ber = errors / len(MESSAGE)

        original_result = detect(INPUT)
        expected_hex = format(int(MESSAGE, 2), "032x")

        original_match = any(
            c["message_hex"].lower() == expected_hex
            for c in original_result["candidates"]
        )

        print("Wysłane bity:", MESSAGE)
        print("Odebrane bity:", received)
        print("Błędne bity:", errors)
        print("BER:", ber)
        print("Sync score oznaczonego:", marked_result["sync_score"])
        print("Sync score oryginału:", original_result["sync_score"])

        assert ber == 0, f"Niepoprawny odczyt: BER = {ber}"
        assert not original_match, "Fałszywa detekcja wiadomości"

        print("TEST AUDIOWMARK ZALICZONY")


if __name__ == "__main__":
    test_audiowmark()
