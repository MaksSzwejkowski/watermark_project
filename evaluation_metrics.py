import pesq
from  pystoi import stoi 
from visqol import VisqolApi

def calculate_stoi(original, attacked, samplerate):
    stoi_score = stoi(original, attacked, samplerate)
    return stoi_score

def calculate_pesq(samplerate, original, attacked): 
    pesq_score = pesq(samplerate, original, attacked)
    return pesq_score

def calculate_visqol(original, attacked):
    api = VisqolApi()
    api.create(mode="speech")
    result = api.measure(original, attacked)
    visqol_score = result.moslqo
    return visqol_score