from pydub import AudioSegment

Plikmp3 = "source.mp3"
Plikwav = "source.wav"

audio = AudioSegment.from_wav(Plikwav)
audio.export(Plikmp3, format="mp3")
