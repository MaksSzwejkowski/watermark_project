from pydub import AudioSegment


def kompresjaMP3(Plikwav, Plikmp3):

    audio = AudioSegment.from_wav(Plikwav)
    audio.export(Plikmp3, format="mp3")

plik_wejsciowy = "test.wav"
plik_wyjsciowy = "test.mp3"

kompresjaMP3(plik_wejsciowy, plik_wyjsciowy)