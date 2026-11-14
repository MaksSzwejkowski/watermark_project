import streamlit as st
import os
import uuid
import soundfile as sf
import numpy as np 
from audio_manipulation import slicing, adding_noise, filtering, changing_amplitude
from compression import kompresjaAAC, kompresjaMP3, kompresjaOGG
from evaluation_metrics import calculate_pesq, calculate_stoi, calculate_visqol
from app_configs import AVAILABLE_BLOCKS, run_pipline
from engine import run_test, ALGORITHMS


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
    st.header("2. Znakowanie wodne")

    algorithm_name = st.selectbox(
        "Wybierz algorytm:",
        list(ALGORITHMS.keys())
    )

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

        result = run_test(
            input_path=file_path,
            algorithm_name=algorithm_name,
            pipeline=st.session_state.pipeline,
            output_dir="wyniki"
        )

        st.write("BER:", result["ber"])
        st.write("Oryginalna wiadomość: ", result["original_bits"])
        st.write("Odebrana wiadomość: ", result["detected_bits"])

        # Odsłuch nagrania ze znakiem wodnym
        st.subheader("Nagranie ze znakiem wodnym")
        st.audio(result["saved_marked_path"])

        # Odsłuch nagrania po zniekształceniach
        if result["saved_attacked_path"] is not None:
            st.subheader("Nagranie po zniekształceniach")
            st.audio(result["saved_attacked_path"])