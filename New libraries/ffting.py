import numpy as np
import math
import random
import physicsing

def open_fft_sample(sample,Fs=44100):
    T = 1 / Fs
    N = len(sample)

    fftedsignal = np.fft.fft(sample, N, norm='forward')
    return fftedsignal,N

def attenuate_ffted(fftedsignal,N,sf,Fs = 44100):
    newsignal = np.zeros(N, dtype=np.complex128)
    freq = np.fft.fftfreq(N, 1/Fs)
    for i in range(len(fftedsignal)):
        newsignal[i] = fftedsignal[i] * (physicsing.quick_attenuate(sf,freq[i]))

    return newsignal

def alterValueByDecibels(value, decibels):
    return value*10**(decibels/10)

def hipass(sample,lowerbound,amount,Fs = 44100):
    T = 1 / Fs
    N = len(sample)
    fftedsignal = np.fft.fft(sample, N, norm='forward')
    # print(fftedsignal)
    newsignal = np.zeros(N, dtype=np.complex128)
    freq = np.fft.fftfreq(N, T)
    for i in range(len(fftedsignal)):
        frequency = freq[i]
        if frequency < lowerbound:
            individualamount = amount * (lowerbound-frequency) / (lowerbound)

        else:
            individualamount = 0
        # print(f"{frequency} -> {individualamount}")
        newsignal[i] += alterValueByDecibels(fftedsignal[i], individualamount)

    else:
        newsignal[i] = fftedsignal[i]

    new_sample = np.real(np.fft.ifft(newsignal, N, norm='forward'))

    return new_sample



def hipass_ffted(fftedsignal,N,lowerbound,Fs = 44100):
    T = 1 / Fs
    N = len(fftedsignal)
    freq = np.fft.fftfreq(N, T)
    found = False
    i = len(freq)
    j = 0
    k = (i+j)//2
    while not found:
        if freq[k] > lowerbound:
             j = k





def phase_shift_ffted(fftedsignal,N,amount,Fs = 44100):
    T = 1 / Fs

    newsignal = np.zeros(N, dtype=np.complex128)
    freq = np.fft.fftfreq(N, T)
    #print(min(np.abs(fftedsignal)))
    for i in range(len(fftedsignal)):
        if abs(fftedsignal[i]) > 10**-8:
            current_phase = np.angle(fftedsignal[i])
            newphase = (current_phase-amount)%(2*math.pi)
            magnitude = abs(fftedsignal[i])
            newthing = magnitude*np.cos(newphase)+1.0j*magnitude*np.sin(newphase)


            # if random.randint(1,10000) == 1:
            #     print(f"{fftedsignal[i]}, {newthing}")
            newsignal[i] = newthing


    return newsignal


def close_fft_sample(signal,N,Fs=44100):
    T = 1 / Fs

    new_sample = np.real(np.fft.ifft(signal, N, norm='forward'))

    return new_sample




def triangleboostfreq(sample, lowerbound, upperbound, primaryres, amount, Fs = 44100):
    T = 1 / Fs
    N = len(sample)
    fftedsignal = np.fft.fft(sample, N, norm='forward')
    # print(fftedsignal)
    newsignal = np.zeros(N, dtype=np.complex128)
    freq = np.fft.fftfreq(N, T)
    for i in range(len(fftedsignal)):

        if lowerbound <= freq[i] <= upperbound:

            # newreal = alterValueByDecibels(fftedsignal[i].real, amount)
            # newimaginary = fftedsignal[i].imag
            # newsignal[i] = newreal + newimaginary * 1.0j
            frequency = freq[i]
            if frequency < primaryres:
                individualamount = amount * (frequency-lowerbound)/(primaryres-lowerbound)

            else:
                individualamount = amount * (upperbound-frequency)/(upperbound-primaryres)
            #print(f"{frequency} -> {individualamount}")
            newsignal[i] += alterValueByDecibels(fftedsignal[i],individualamount)

        else:
            newsignal[i] = fftedsignal[i]

    new_sample = np.real(np.fft.ifft(newsignal, N, norm='forward'))

    return new_sample