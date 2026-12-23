from pydub import AudioSegment


def compress_mp3(input_path, output_path):
    audio = AudioSegment.from_wav(input_path)
    audio.export(output_path, format="mp3")


def compress_ogg(input_path, output_path):
    audio = AudioSegment.from_wav(input_path)
    audio.export(output_path, format="ogg")


def compress_aac(input_path, output_path):
    audio = AudioSegment.from_wav(input_path)
    audio.export(output_path, format="adts", codec="aac")