
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

from adapters.audioseal_adapter import embed, detect

INPUT = Path(__file__).with_name("test.wav")
MESSAGE = "1011001110001111"


def test_audioseal():
    with TemporaryDirectory() as temp_dir:
        output = Path(temp_dir) / "marked.wav"
        embed(INPUT, output, MESSAGE)

        with wave.open(str(INPUT), "rb") as source, wave.open(str(output), "rb") as marked:
            assert marked.getnframes() == source.getnframes()
            assert marked.getframerate() == source.getframerate()
            assert marked.getnchannels() == source.getnchannels()
            assert marked.getsampwidth() == 2

        marked_result = detect(output)
        original_result = detect(INPUT)

        assert marked_result["detected_bits"] == MESSAGE
        assert marked_result["score"] > original_result["score"]
        print("AudioSeal OK · pełna długość WAV i BER = 0")


if __name__ == "__main__":
    test_audioseal()
