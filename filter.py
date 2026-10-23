import scipy 
import numpy as np 


class Lowpass:
    def __init__(self, freq, order):
        self.freq = freq
        self.order = order

    def makeFilter(self):
        fdp = scipy.signal.butter(self.order, self.freq, btype='low', fs=44100)
        return fdp 

class Highpass:
    def __init__(self, freq, order):
        self.freq = freq
        self.order = order

    def makeFilter(self):
        fgp = scipy.signal.butter(self.order, self.freq, btype='high', fs=44100)
        return fgp 

class Bandpass:
    def __init__(self, freq, order):
        self.freq = freq
        self.order = order

    def makeFilter(self):
        fpp = scipy.signal.butter(self.order, self.freq, btype='bandpass', fs=44100)
        return fpp 

class Bandstop:
    def __init__(self, freq, order):
        self.freq = freq
        self.order = order

    def makeFilter(self):
        fpz = scipy.signal.butter(self.order, self.freq, btype='bandstop', fs=44100)
        return fpz 


freq_high = 10000
freq_low = 2000
order = 4
FGP = Highpass(freq_high, order)
FDP = Lowpass(freq_low, order)
FPP = Bandpass(freq_low, freq_high)
FPZ = Bandstop(freq_low, freq_high)

H_fgp = FGP.makeFilter()
H_fdp = FDP.makeFilter()
H_fpp = FPP.makeFilter()
H_fpz = FPZ.makeFilter()