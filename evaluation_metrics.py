import pesq
from  pystoi import stoi 
from visqol import VisqolApi
import numpy as np 
import librosa

def calculate_stoi(original, attacked, samplerate):
    stoi_score = stoi(original, attacked, samplerate)
    return stoi_score

def calculate_pesq(samplerate, original, attacked):
    if samplerate != 16000:
        original = librosa.resample(
            original, orig_sr=samplerate, target_sr=16000
        )
        attacked = librosa.resample(
            attacked, orig_sr=samplerate, target_sr=16000
        )

    return pesq.pesq(16000, original, attacked, mode="wb")
def calculate_SISNR(original, attacked, eps):
    original = original - np.mean(original)
    attacked = attacked - np.mean(attacked)
    dot = np.sum(attacked * original)
    s_original_energy = np.sum(original**2) + eps
    s_original = (dot/s_original_energy) * original
    e_noise = attacked - s_original
    si_snr = 10*np.log10((np.sum(s_original**2) + eps)/(np.sum(e_noise**2) + eps))
    return float(si_snr)

def calculate_SNR(original, attacked):
    original = np.asarray(original, dtype=np.float64)
    attacked = np.asarray(attacked, dtype=np.float64)
    noise = attacked - original
    signal_power = np.sum(original ** 2)
    noise_power = np.sum(noise ** 2)
    if noise_power == 0:
        return float('inf')
    snr = 10 * np.log10(signal_power / noise_power)      
    return snr

api = VisqolApi()
api.create(mode="speech")
def calculate_visqol(original_path, attacked_path):
    visqol_score = api.measure(str(original_path), str(attacked_path))
    return visqol_score.moslqo
