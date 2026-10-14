import streamlit as st
import os

# Tworzymy folder na tymczasowe pliki audio (jeśli nie istnieje)
SAVE_DIR = "temp_audio"
if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)

st.title("Testowy System Znakowania Audio")

# Tor 1: Wgrywanie pliku
st.header("1. Wejście (Tor 1)")
uploaded_file = st.file_uploader("Wybierz plik audio", type=['wav', 'flac', 'mp3', 'm4a'])

# Tor 2: Źródło z mikrofonu 
st.header("2. Mikrofon (Tor 2)")
st.info("Opcja nagrywania strumienia z mikrofonu zostanie zaimplementowana wkrótce.")

if uploaded_file is not None:
    # Odtwarzacz oryginalnego pliku
    st.audio(uploaded_file)
    
    # KROK A: Zapisanie pliku fizycznie na dysku Linuksa -> wynikiem jest np. temp_audio/test.wav
    file_path = os.path.join(SAVE_DIR, uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    st.success(f"Plik został fizycznie zapisany na maszynie wirtualnej w: {file_path}")

    st.divider() # Pozioma linia oddzielająca

    # KROK B: Symulator Ataków (Interfejs)
    st.header("3. Kanał Transmisyjny (Ataki)")
    
    # Wybór zniekształcenia
    attack_type = st.selectbox(
        "Wybierz rodzaj zniekształcenia sygnału:",
        ["Brak (Czysty kanał)", "Dodanie Szumu (AWGN)", "Kompresja MP3", "Przycinanie (Crop)"]
    )
    
    # Konfiguracja parametrów ataku w zależności od wyboru
    attack_params = {} # Słownik do przechowywania wybranych parametrów
    
    if attack_type == "Dodanie Szumu (AWGN)":
        # Suwak dla amplitudy szumu (od 0.0 do 1.0, domyślnie 0.1, skok 0.05)
        st.write("Parametry szumu:")
        noise_amplitude = st.slider("Amplituda szumu", min_value=0.0, max_value=1.0, value=0.1, step=0.05)
        attack_params['amplitude'] = noise_amplitude
        
    elif attack_type == "Kompresja MP3":
        # Suwak dla bitrate (od 32k do 320k, domyślnie 64k)
        st.write("Parametry kompresji:")
        bitrate = st.select_slider("Bitrate (kbps)", options=[32, 64, 96, 128, 192, 256, 320], value=64)
        attack_params['bitrate'] = f"{bitrate}k"
        
    elif attack_type == "Przycinanie (Crop)":
        # Podwójny suwak do wyboru zakresu przycięcia (w procentach pliku)
        st.write("Parametry przycięcia:")
        crop_range = st.slider("Zachowaj fragment (w % długości)", min_value=0, max_value=100, value=(10, 90))
        attack_params['crop_start_pct'] = crop_range[0]
        attack_params['crop_end_pct'] = crop_range[1]
    
    # Przycisk uruchamiający przetwarzanie
    if st.button("Uruchom przetwarzanie"):
        st.info(f"Rozpoczynam przetwarzanie pliku... Wybrany atak: {attack_type}")
        if attack_type != "Brak (Czysty kanał)":
             st.write(f"Z parametrami: {attack_params}")
        
        # --- TUTAJ W PRZYSZŁOŚCI WEPNIEMY NASZ KOD PYTHONOWY ---
        # 1. Załadowanie modelu (np. AudioSeal)
        # 2. Wstrzyknięcie znaku
        # 3. Nałożenie wybranego ataku (np. szumu)
        # 4. Wyciągnięcie znaku i obliczenie metryk (SNR, BER)
        
        st.warning("Przetwarzanie jeszcze nie jest zaimplementowane. To jest nasze aktualne miejsce pracy!")