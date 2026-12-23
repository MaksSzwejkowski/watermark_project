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

if __name__ == "__main__":
    data, samplerate = sf.read('test.wav')
    new_data = data 
    on = int(input("Program do manipulacji audio, aby rozpocząć wciśnij 1, żeby zakończyć wciśnij 0 "))
    while(on == 1):
        action = input('Jak chcesz zmienić swoje audio? (v - zmienić glośność, w - wyciąć fragment, s - dodać szum biały): ')

        if(action == 'v' or action=='V'):
            volume = float(input('Podaj o ile ma być zwiększona/zmniejszona głośność: '))
            new_data = changing_amplitude(new_data, volume)
            on = int(input("Żeby kontynuować wciśnij 1, żeby skończyć wciśnij 0 "))

        if(action == 'w' or action =='W'):
            start = int(samplerate * float(input('Podaj początek wycinka w milisekundach: ')) / 1000)
            end = int(samplerate * float(input('Podaj koniec wycinka w milisekundach: ')) / 1000)
            new_data = slicing(new_data, start, end)
            on = int(input("Żeby kontynuować wciśnij 1, żeby skończyć wciśnij 0 "))

        if(action == 's' or action == 'S'):
            new_data = adding_noise(new_data, 0.01)
            on = int(input("Żeby kontynuować wciśnij 1, żeby skończyć wciśnij 0 "))


    sf.write("new_test.wav", new_data, samplerate)
