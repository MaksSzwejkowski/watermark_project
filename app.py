import streamlit as st
import os
import soundfile as sf
import numpy as np 
from audio_manipulation import slicing, adding_noise, filtering, changing_amplitude
from compression import kompresjaAAC, kompresjaMP3, kompresjaOGG
from evaluation_metrics import calculate_pesq, calculate_stoi, calculate_visqol


def add_options():
    option = st.session_state.attacks
    if option != "Brak":
        st.session_state.chosen_options.append(option)

def delete_option(i):
    if 0 <= i < len(st.session_state.chosen_options):
        st.session_state.chosen_options.pop(i)

SAVE_DIR = "temp_audio"
if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)

st.title("System do testowania algorytmów znakowania wodnego fonii")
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
    st.divider()
    attack_params = {}

    if "chosen_options" not in st.session_state:
        st.session_state.chosen_options = []

    st.header("3. Kanał Transmisyjny")
    attack_type = st.selectbox(
        "Wybierz rodzaj zniekształcenia sygnału:",
        ["Brak", "Dodanie szumu", "Kompresja", "Przycinanie", "Zmiana głośności", "Filtracja"], key="attacks", on_change=add_options
    )
 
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
        volume = st.slider("Głośność", min_value=0.0, max_value=1.0, step=0.05)
        attack_params['volume'] = volume

    elif attack_type == "Filtracja":
        filter_type = st.selectbox(
            "Wybierz rodzaj filtru:",
            ["Filtr dolnoprzepustowy", "Filtr górnoprzepustowy", "Filtr pasmowoprzepustowy", "Filtr pasmowozaporowy"])
        attack_params['filter_type'] = filter_type
        if filter_type == "Filtr dolnoprzepustowy" or filter_type == "Filtr górnoprzepustowy":     
            frequency = st.slider("Częstotliwość", min_value=1, max_value=int(samplerate/2), step=100)
            attack_params['frequency'] = frequency
        elif filter_type == "Filtr pasmowoprzepustowy" or filter_type == "Filtr pasmowozaporowy":
            frequency_range = st.slider("Częstotliwość - początek pasma", min_value=1, max_value=int(samplerate/2), value=(100, 1000), step=100)
            attack_params['frequency_start'] = frequency_range[0]
            attack_params['frequency_stop'] = frequency_range[1]
            frequency_start = frequency_range[0]
            frequency_stop = frequency_range[1]

    if not st.session_state.chosen_options:
            st.info("Tor przetwarzania jest pusty")
    else:
        st.subheader("Tor przetwarzania")
        for i, option in enumerate(st.session_state.chosen_options):
            col1, col2 = st.columns([0.85, 0.15])
            with col1:
                st.markdown(f"**{i+1}.** {option}")
            with col2:
                st.button("X", key=f"del_{i}", on_click=delete_option, args=(i,))

    if st.button("Uruchom przetwarzanie"):
        st.info(f"Wybrany atak: {attack_type}")
        #Nad tym watermarked_audio trzeba będzie zarzucić te algorytmy znakowania, to powiedz mi potem kto ma to zrobić

        watermarked_audio = "temp_audio/watermarked.wav"
        attacked_audio = "temp_audio/attacked.wav"

        if attack_type == "Brak":
            attacked_audio = watermarked_audio

        elif attack_type == "Dodanie szumu":
            new_data = adding_noise(new_data, noise_amplitude)
            sf.write("temp_audio/attacked.wav", new_data, samplerate)
            
        elif attack_type == "Kompresja":
            if compression_type == "MP3":
                attacked_audio = "temp_audio/attacked.mp3"
                kompresjaMP3(uploaded_file, attacked_audio)
            elif compression_type == "AAC":
                attacked_audio = "temp_audio/attacked.aac"
                kompresjaAAC(uploaded_file, attacked_audio)
            elif compression_type == "OGG":
                attacked_audio = "temp_audio/attacked.ogg"
                kompresjaOGG(uploaded_file, attacked_audio)

        elif attack_type == "Przycinanie":
            start = samplerate * int(crop_range[0])
            end = samplerate * int(crop_range[1])
            start = max(0, start)
            end = min(len(new_data), end)
            new_data = slicing(new_data, start, end)
            sf.write("temp_audio/attacked.wav", new_data, samplerate)

        elif attack_type == "Filtracja":
            if filter_type == "Filtr dolnoprzepustowy":
                new_data = filtering(new_data, frequency, 'low', samplerate)
            elif filter_type == "Filtr górnoprzepustowy":
                new_data = filtering(new_data, frequency, 'high', samplerate)
            elif  filter_type == "Filtr pasmowoprzepustowy":
                new_data = filtering(new_data, [frequency_start, frequency_stop], 'bandpass', samplerate)
            elif filter_type == "Filtr pasmowozaporowy":
                new_data = filtering(new_data, [frequency_start, frequency_stop], 'bandstop', samplerate)
            sf.write("temp_audio/attacked.wav", new_data, samplerate)
    
        elif attack_type == "Zmiana głośności":
            new_data = changing_amplitude(new_data, volume)
            sf.write("temp_audio/attacked.wav", new_data, samplerate)

        st.audio(attacked_audio)