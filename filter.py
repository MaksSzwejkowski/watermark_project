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

freq_high = 10000
freq_low = 2000
order = 4
FGP = Highpass(freq_high, order)
FDP = Lowpass(freq_low, order)

H_fgp = FGP.makeFilter()
H_fdp = FDP.makeFilter()

