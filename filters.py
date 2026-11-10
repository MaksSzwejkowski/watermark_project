import scipy 
import numpy as np 


def makeFilter(freq, btype, fs, order=4):
    return scipy.signal.butter(order, freq, btype=btype, fs=fs)

fs = 44100

H_fgp = makeFilter(10000, 'high', fs=fs)
H_fdp = makeFilter(2000, 'low', fs=fs)
H_fpp = makeFilter([2000, 10000], 'bandpass', fs=fs)
H_fpz = makeFilter([2000, 10000], 'bandstop', fs=fs)
