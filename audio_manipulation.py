import numpy as np 
import soundfile as sf
from scipy import signal


def slicing(data, start, end):
    cut_data = data[start:end]
    return cut_data

def changing_amplitude(sample, volume):
    new_audio = sample * volume
    return new_audio

def adding_noise(sample, noise_amplitude=0.01):
    noise = np.random.normal(0, noise_amplitude, sample.shape)
    noisy_audio = sample + noise
    return noisy_audio

def filtering(x, freq, btype, fs, order=4):
    sos = signal.butter(order, freq, btype=btype, fs=fs, output="sos")
    return signal.sosfilt(sos, x, axis=0)