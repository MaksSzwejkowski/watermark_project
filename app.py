import streamlit as st
import os
import uuid
import soundfile as sf
import numpy as np 
from audio_manipulation import slicing, adding_noise, filtering, changing_amplitude
from compression import kompresjaAAC, kompresjaMP3, kompresjaOGG
from evaluation_metrics import calculate_pesq, calculate_stoi, calculate_visqol
from app_configs import AVAILABLE_BLOCKS, run_pipline


if "pipeline" not in st.session_state:
        st.session_state.pipeline = []

def add_options():
    chosen = attack_type = st.session_state.attacks
    if chosen != "Brak":
        st.session_state.pipeline.append({
        "id": str(uuid.uuid4()),
        "type": attack_type,
        "params": {}
    })
        st.session_state.attacks = "Brak"

def delete_option(step_id):
    st.session_state.pipeline =[step for step in st.session_state.pipeline if step["id"]!=step_id]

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
    new_data = data.copy() 
    st.divider()

    st.header("3. Kanał Transmisyjny")
    st.selectbox(
        "Wybierz rodzaj zniekształcenia sygnału:",
        AVAILABLE_BLOCKS, key="attacks", on_change=add_options
    )
    if not st.session_state.pipeline:
        st.info("Tor przetwarzania jest pusty")
    else:
        st.subheader("Tor przetwarzania")
        for i, step in enumerate(st.session_state.pipeline):
            uid = step["id"]
            attack_type = step["type"]
            params = step["params"]

            col1, col2 = st.columns([0.85, 0.15])
            with col1:
                st.markdown(f"**{i+1}. {step["type"]}**")
            with col2:
                st.button("X", key=f"del_{step["id"]}", on_click=delete_option, args=(step["id"], ))

            if attack_type == "Dodanie szumu":
                st.write("Parametry szumu:")
                params["noise_amplitude"] = st.slider("Amplituda szumu", min_value=0.0, max_value=1.0, value=params.get("noise_amplitude"), step=0.05, key=f"noise_{uid}")

            elif attack_type == "Kompresja":
                params["compression_type"] = st.selectbox(
                            "Wybierz rodzaj kompresji:",
                            ["MP3", "AAC", "OGG"], key=f"compression_{uid}")

            elif attack_type == "Przycinanie":
                st.write("Parametry przycięcia:")
                total_duration = int(len(data)/samplerate)
                params["crop_range"] = st.slider("Zachowaj fragment", min_value=0, max_value=total_duration, value=(params.get("crop_range", (0, total_duration))), step=1, key=f'crop_{uid}')

            elif attack_type == "Zmiana głośności":
                st.write("Głośność:")
                params["volume"] = st.slider("Głośność", min_value=0.0, max_value=1.0, value=params.get("volume"), step=0.05, key=f"vol_{uid}")

            elif attack_type == "Filtracja":
                params["filter_type"] = st.selectbox(
                    "Wybierz rodzaj filtru:",
                    ["Filtr dolnoprzepustowy", "Filtr górnoprzepustowy", "Filtr pasmowoprzepustowy", "Filtr pasmowozaporowy"],
                    key=f"ftype_{uid}")           
                if params["filter_type"] in ["Filtr dolnoprzepustowy","Filtr górnoprzepustowy"]:     
                    params["frequency"] = st.slider("Częstotliwość", min_value=1, max_value=int(samplerate/2), value = params.get("frequency"), step=100, key=f"freq_{uid}")
                elif params["filter_type"] in ["Filtr pasmowoprzepustowy","Filtr pasmowozaporowy"]: 
                    params["freq_start"], params["freq_stop"] = st.slider("Pasmo częstotliwości", min_value=1, max_value=int(samplerate/2), value=(params.get("freq_start", 1), params.get("freq_stop", 1000)), step=100, key=f"band_{uid}")
                

    if st.button("Uruchom przetwarzanie"):
        changed_data = run_pipline(new_data, samplerate, st.session_state.pipeline)
        attacked_audio = "temp_audio/attacked.wav"
        sf.write("temp_audio/attacked.wav", changed_data, samplerate)
        st.audio(attacked_audio)
        #Nad tym watermarked_audio trzeba będzie zarzucić te algorytmy znakowania, to powiedz mi potem kto ma to zrobić
'''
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
'''