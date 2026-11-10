import numpy as np 
import soundfile as sf
from pydub import AudioSegment
import scipy


def slicing(data, start, end):
    cut_data = data[start:end]
    return cut_data

def changing_amplitude(sample, volume):
    new_audio = sample * volume
    return new_audio

def adding_noise(sample, noise):
    noise = np.random.normal(0, 0.01, sample.shape)
    noisy_audio = sample + noise
    return noisy_audio

def kompresjaMP3(Plikwav, Plikmp3):
    audio = AudioSegment.from_wav(Plikwav)
    audio.export(Plikmp3, format="mp3")

def makeFilter(freq, btype, fs, order=4):
    return scipy.signal.butter(order, freq, btype=btype, fs=fs)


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
            start = samplerate * int(input('Podaj początek wycinka w milisekundach: '))
            end = samplerate * int(input('Podaj koniec wycinka w milisekundach: '))
            new_data = slicing(new_data, start, end)
            on = int(input("Żeby kontynuować wciśnij 1, żeby skończyć wciśnij 0 "))

        if(action == 's' or action == 'S'):
            noise = np.random.normal(0, 0.01, data.shape)
            new_data = adding_noise(new_data, noise)
            on = int(input("Żeby kontynuować wciśnij 1, żeby skończyć wciśnij 0 "))


    sf.write("new_test.wav", new_data, samplerate)
