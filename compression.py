from pydub import AudioSegment

def kompresjaMP3(plikwav, plikmp3):
    audio = AudioSegment.from_wav(plikwav)
    audio.export(plikmp3, format="mp3")

def kompresjaOGG(plikwav, plikogg):
    audio = AudioSegment.from_wav(plikwav)
    audio.export(plikogg, format="ogg")

def kompresjaAAC(plikwav, plikaac):
    audio = AudioSegment.from_wav(plikwav)
    audio.export(plikaac, format="aac")

plik_wejsciowy = "test.wav"
plik_wyjsciowy = "test.aac"

kompresjaMP3(plik_wejsciowy, plik_wyjsciowy)
