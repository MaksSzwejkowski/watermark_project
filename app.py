import streamlit as st
import os
import soundfile as sf
import numpy as np 
from audio_manipulation import slicing, adding_noise, changing_amplitude, kompresjaMP3



# Tworzymy folder na tymczasowe pliki audio (jeśli nie istnieje)
SAVE_DIR = "temp_audio"
if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)

st.title("System do testowania algorytmów znakowania wodnego fonii")

# Tor 1: Wgrywanie pliku
st.header("1. Wejście")
uploaded_file = st.file_uploader("Wybierz plik audio", type=['wav'])


if uploaded_file is not None:
    st.audio(uploaded_file)

    file_path = os.path.join(SAVE_DIR, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    st.success(f"Plik został fizycznie zapisany: {file_path}")
    data, samplerate = sf.read(f'{file_path}')
    new_data = data 
    st.divider() # Pozioma linia oddzielająca
    st.header("3. Kanał Transmisyjny")

    attack_type = st.selectbox(
        "Wybierz rodzaj zniekształcenia sygnału:",
        ["Brak", "Dodanie szumu", "Kompresja", "Przycinanie", "Zmiana głośności", "Filtracja"]
    )
    attack_params = {}
    
    if attack_type == "Dodanie szumu":
        st.write("Parametry szumu:")
        noise_amplitude = st.slider("Amplituda szumu", min_value=0.0, max_value=1.0, value=0.1, step=0.05)
        attack_params['amplitude'] = noise_amplitude
        
    elif attack_type == "Kompresja":
        compression_type = st.selectbox(
                    "Wybierz rodzaj kompresji:",
                    ["MP3", "AAC", "OGG"])
        attack_params['compression_type'] = compression_type
        
    elif attack_type == "Przycinanie":
        st.write("Parametry przycięcia:")
        total_duration = int(len(data)/samplerate)
        crop_range = st.slider("Zachowaj fragment", min_value=0, max_value=total_duration, value=(0, total_duration), step=1)
        attack_params['crop_start_pct'] = crop_range[0]
        attack_params['crop_end_pct'] = crop_range[1]

    elif attack_type == "Zmiana głośności":
            st.write("Głośność:")
            volume = st.slider("Głośność", min_value=0.0, max_value=100.0, step=5.0)
            attack_params['volume'] = volume

    elif attack_type == "Filtracja":
        filter_type = st.selectbox(
            "Wybierz rodzaj filtru:",
            ["Filtr dolnoprzepustowy", "Filtr górnoprzepustowy", "Filtr pasmowoprzepustowy", "Filtr pasmowozaporowy"])
        attack_params['filter_type'] = filter_type

    if st.button("Uruchom przetwarzanie"):
        st.info(f"Wybrany atak: {attack_type}")
        #Nad tym watermarked_audio trzeba będzie zarzucić te algorytmy znakowania, to powiedz mi potem kto ma to zrobić

        watermarked_audio = "temp_audio/watermarked.wav"
        attacked_audio = "temp_audio/attacked.wav"

        if attack_type == "Brak":
            attacked_audio = watermarked_audio

        elif attack_type == "Dodanie szumu":
            noise = np.random.normal(0, noise_amplitude, data.shape)
            new_data = adding_noise(new_data, noise)

        elif attack_type == "Kompresja":
            if compression_type == "MP3":
                attacked_audio_mp3 = "temp_audio/attacked.mp3"
                kompresjaMP3(attacked_audio, attacked_audio_mp3)
            elif compression_type == "AAC":
                pass
            elif compression_type == "OGG":
                pass

        elif attack_type == "Przycinanie":
            start = samplerate * int(crop_range[0])
            end = samplerate * int(crop_range[1])
            start = max(0, start)
            end = min(len(new_data), end)
            new_data = slicing(new_data, start, end)

        elif attack_type == "Filtracja":
            if filter_type == "Filtr dolnoprzepustowy":
                pass
            elif filter_type == "Filtr górnoprzepustowy":
                pass
            elif  filter_type == "Filtr pasmowoprzepustowy":
                pass
            elif filter_type == "Filtr pasmowozaporowy":
                pass


        elif attack_type == "Zmiana głośności":
            pass

        sf.write("temp_audio/attacked.wav", new_data, samplerate)
        st.audio(new_data, sample_rate=samplerate) 