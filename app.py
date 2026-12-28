import streamlit as st
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import uuid
import soundfile as sf
from app_configs import AVAILABLE_BLOCKS
from engine import run_test, ALGORITHMS
from copy import deepcopy
import numpy as np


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

st.title("System do testowania algorytmów znakowania wodnego fonii")
st.header("1. Wejście")

source = st.radio("Źródło nagrania", ["Plik WAV", "Mikrofon"], horizontal=True)

if source == "Mikrofon":
    uploaded_file = st.audio_input("Nagraj dźwięk", sample_rate=16000)
else:
    uploaded_file = st.file_uploader("Wybierz plik audio", type=["wav"])

if uploaded_file is not None:
    try:
        audio_info = sf.info(BytesIO(uploaded_file.getbuffer()))
        if audio_info.format not in {"WAV", "WAVEX"} or audio_info.frames == 0:
            raise ValueError("Nagranie musi być niepustym plikiem WAV.")
    except (RuntimeError, ValueError) as exc:
        st.error(f"Nie można wczytać nagrania. {exc}")
        st.stop()

    samplerate = audio_info.samplerate
    st.audio(uploaded_file, format="audio/wav")
    st.caption(f"Długość {audio_info.duration:.2f} s · {samplerate} Hz")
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
                params["snr_db"] = st.slider(
                    "Zadany SNR [dB]",
                    min_value=0, max_value=50, value=20, step=1,
                    key=f"snr_{uid}",
                    help="Im wyższy SNR, tym słabszy szum. Poziom odniesienia to oryginalne nagranie.",
                )
            elif attack_type == "Kompresja":
                params["compression_type"] = st.selectbox(
                            "Wybierz rodzaj kompresji:",
                            ["MP3", "AAC", "OGG"], key=f"compression_{uid}")
            elif attack_type == "Przycinanie":
                params["crop_range"] = st.slider(
                    "Zachowaj fragment (s)",
                    min_value=0.0,
                    max_value=audio_info.duration,
                    value=(0.0, audio_info.duration),
                    step=min(0.01, audio_info.duration),
                    key=f"crop_{uid}_{uploaded_file.file_id}",
                )
            elif attack_type == "Zmiana głośności":
                st.write("Głośność:")
                params["volume"] = st.slider("Głośność", min_value=0.0, max_value=1.0, value=params.get("volume"), step=0.05, key=f"vol_{uid}")
            elif attack_type == "Filtracja":
                params["filter_type"] = st.selectbox(
                    "Wybierz rodzaj filtru:",
                    ["Filtr dolnoprzepustowy", "Filtr górnoprzepustowy", "Filtr pasmowoprzepustowy", "Filtr pasmowozaporowy"],
                    key=f"ftype_{uid}")           
                if params["filter_type"] in ["Filtr dolnoprzepustowy","Filtr górnoprzepustowy"]:     
                    params["frequency"] = st.slider("Częstotliwość", min_value=1, max_value=(samplerate - 1) // 2 , value = params.get("frequency"), step=100, key=f"freq_{uid}")
                elif params["filter_type"] in ["Filtr pasmowoprzepustowy", "Filtr pasmowozaporowy"]:
                    params["freq_start"], params["freq_stop"] = st.slider(
                        "Pasmo częstotliwości",
                        min_value=1,
                        max_value=(samplerate - 1) // 2,
                        value=(params.get("freq_start", 1), params.get("freq_stop", 1000)),
                        step=100,
                        key=f"band_{uid}"
                    )

                    if params["freq_start"] >= params["freq_stop"]:
                        st.error("Dolna częstotliwość musi być mniejsza od górnej.")
                        st.stop()
                
    if st.button("Uruchom przetwarzanie"):
        with st.spinner("Przetwarzanie nagrania…"), TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "input.wav"
            file_path.write_bytes(uploaded_file.getbuffer())

            pipeline = deepcopy(st.session_state.pipeline)
            noise_steps = [s for s in pipeline if s["type"] == "Dodanie szumu"]

            if noise_steps:
                original, _ = sf.read(file_path)
                rms = float(np.sqrt(np.mean(np.square(original))))

                if not np.isfinite(rms) or rms == 0:
                    st.error("Nie można ustawić SNR dla ciszy lub nieprawidłowego sygnału.")
                    st.stop()

                for step in noise_steps:
                    snr_db = step["params"].pop("snr_db")
                    step["params"]["noise_amplitude"] = rms * 10 ** (-snr_db / 20)

            result = run_test(
                input_path=file_path,
                algorithm_name=algorithm_name,
                pipeline=pipeline,
                output_dir="wyniki",
            )

        baseline_ber = result["baseline_ber"]
        st.write(
            "BER przed zniekształceniami:",
            "Brak odczytu" if baseline_ber is None else baseline_ber,
        )

        if result["saved_attacked_path"] is not None:
            attacked_ber = result["attacked_ber"]
            st.write(
                "BER po zniekształceniach:",
                "Brak odczytu" if attacked_ber is None else attacked_ber,
            )

        if result["metrics_note"]:
            st.caption(result["metrics_note"])

        for key, label in (
            ("SNR", "SNR"),
            ("PESQ", "PESQ"),
            ("SISNR", "SI-SNR"),
            ("STOI", "STOI"),
            ("ViSQOL", "ViSQOL"),
        ):
            value = result[key]
            display_value = "—" if value is None else f"{value:.3f}"
            st.write(f"{label}: {display_value}")

        detected_bits = result["detected_bits"] or "Brak odczytu"
        st.code(
            f"Oryginalna wiadomość: {result['original_bits']}\n"
            f"Odebrana wiadomość:   {detected_bits}"
        )
        st.subheader("Nagranie ze znakiem wodnym")
        st.audio(result["saved_marked_path"])
        if result["saved_attacked_path"] is not None:
            st.subheader("Nagranie po zniekształceniach")
            st.audio(result["saved_attacked_path"])
