import os 
import soundfile as sf
import librosa
from audio_manipulation import adding_noise, slicing, filtering, changing_amplitude
from compression import compress_aac, compress_mp3, compress_ogg

AVAILABLE_BLOCKS = {"Brak", "Dodanie szumu", "Kompresja", "Przycinanie", "Zmiana głośności", "Filtracja"}

def run_pipeline(data, samplerate, pipeline):
    new_data = data.copy()

    for step in pipeline:
        attack_type = step["type"]
        params = step["params"]

        if attack_type == "Brak":
            pass

        elif attack_type == "Dodanie szumu":
            new_data = adding_noise(new_data, params["noise_amplitude"])
            
        elif attack_type == "Kompresja":
            os.makedirs("temp_audio", exist_ok=True)
            temp_new_data = "temp_audio/temp_new_data.wav"
            sf.write(temp_new_data, new_data, samplerate)
            compression_type = params["compression_type"]
            if compression_type == "MP3":
                attacked_audio = "temp_audio/attacked.mp3"
                compress_mp3(temp_new_data, attacked_audio)
            elif compression_type == "AAC":
                attacked_audio = "temp_audio/attacked.aac"
                compress_aac(temp_new_data, attacked_audio)
            elif compression_type == "OGG":
                attacked_audio = "temp_audio/attacked.ogg"
                compress_ogg(temp_new_data, attacked_audio)
            new_data, samplerate = librosa.load(attacked_audio, sr=None, mono=False)
            if new_data.ndim == 2:
                new_data = new_data.T

        elif attack_type == "Przycinanie":
            crop_start, crop_end = params["crop_range"]
            start = max(0, int(samplerate*crop_start))
            end = min(len(new_data), int(samplerate*crop_end))
            new_data = slicing(new_data, start, end)

        elif attack_type == "Filtracja":
            filter_type = params["filter_type"]
            if filter_type == "Filtr dolnoprzepustowy":
                new_data = filtering(new_data, params["frequency"], 'low', samplerate)
            elif filter_type == "Filtr górnoprzepustowy":
                new_data = filtering(new_data, params["frequency"], 'high', samplerate)
            elif  filter_type == "Filtr pasmowoprzepustowy":
                new_data = filtering(new_data, [params["freq_start"], params["freq_stop"]], 'bandpass', samplerate)
            elif filter_type == "Filtr pasmowozaporowy":
                new_data = filtering(new_data, [params["freq_start"], params["freq_stop"]], 'bandstop', samplerate)
    
        elif attack_type == "Zmiana głośności":
            new_data = changing_amplitude(new_data, params["volume"])

    return new_data

