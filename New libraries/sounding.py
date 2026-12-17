import numpy as np
import pyaudio
from wavio import read
from spacing import Physical,PhysHead,RectPhysical
import physicsing
import matplotlib.pyplot as plt
import ffting
import math
import time
import random

p = pyaudio.PyAudio()

SR = 44100
SOS = 340

class AudioManager:
    def __init__(self,channels = 2, samplerate = SR):
        self.samplerate = samplerate
        self.stream = p.open(format = pyaudio.paFloat32,
                             channels = 2,
                             rate = self.samplerate,
                             output = True,)
        #I see no reason to have sounds take longer than 2 seconds
        self.length = 2 * samplerate

        self._lframes = np.zeros(self.length)
        self._rframes = np.zeros(self.length)
        self._index = 0

    def queueSoundFrame(self,valuel,valuer,offsetl = 0,offsetr = 0):
        #adding sound to left
        lindex = int(self._index + offsetl*self.samplerate) % self.length
        self._lframes[lindex] += valuel
        #adding sound to right
        rindex = int(self._index + offsetr*self.samplerate) % self.length
        self._rframes[rindex] += valuer

    def queueSoundChunk(self,chunkl,chunkr,offsetl = 0,offsetr = 0):
        lindex = int(self._index + offsetl*self.samplerate) % self.length
        for i in range(len(chunkl)):
            self._lframes[(lindex+i)%len(self._lframes)] += chunkl[i]

        rindex = int(self._index + offsetr*self.samplerate) % self.length
        for i in range(len(chunkr)):
            self._rframes[(rindex+i)%len(self._rframes)] += chunkr[i]


    def cycle(self):
        self.playFrame()
        self._index += 1
        self._index %= self.length


    def playFrame(self):
        currentl = self._lframes[self._index]
        currentr = self._rframes[self._index]
        outputbytes = np.array([currentl,currentr], 'float32').tobytes()  #
        self.stream.write(outputbytes)
        self._lframes[self._index] = 0.0
        self._rframes[self._index] = 0.0


class Sounder:
    def __init__(self,phys,looping = True):
        self.sounds = [np.array([])]
        self.lsound = [np.array([])]
        self.rsound = [np.array([])]
        self.whichsound = 0
        self.index = 0
        self.playing = True
        self.phys = phys
        self.nextimportantframe = 0
        self.profiler = Profiler(phys)
        self.updatespeed = SR//100
        self.looping = looping
        self.done = False


    def set_sound_as_file(self,filename,index = 0, volume = 1.0):
        while index >= len(self.sounds):
            self.sounds.append(np.array([]))
            self.lsound.append(np.array([]))
            self.rsound.append(np.array([]))
        filedata = (read(filename).data).tolist()
        if len(filedata[0]) == 1:
            sound = [item[0] for item in filedata]
        else:  # len(filedata[0]) == 2:
            sound = [item[1] for item in filedata]

        # any sound files entered in will automatically adjust themselves so that no frame > 1
        loudest = max(sound)
        for i in range(0, len(sound)):
            sound[i] /= loudest
            sound[i] *= volume
        self.sounds[index] = sound
        self.lsound[index] = np.zeros(len(self.sounds[index]))
        self.rsound[index] = np.zeros(len(self.sounds[index]))



    def sendFrame(self,manager,delayl=0.0,delayr=0.0):
        offsetl = delayl//SR
        offsetr = delayr//SR
        framel = self.lsound[self.whichsound][self.index]
        framer = self.rsound[self.whichsound][self.index]
        manager.queueSoundFrame(framel,framer,offsetl,offsetr)

    def sendChunk(self,f1,f2,manager,delayl=0.0,delayr=0.0):
        offsetl = delayl//SR
        offsetr = delayr//SR

        chunkl = self.lsound[self.whichsound][f1:f2]
        chunkr = self.rsound[self.whichsound][f1:f2]


        manager.queueSoundChunk(chunkl,chunkr,delayl,delayr)


    def cycle(self,listener):
        if self.playing:
            if self.index%self.updatespeed == 0:
                self.profile(listener)
                f1 = self.index
                f2 = min(self.index+self.updatespeed,len(self.sounds[self.whichsound]))
                self.sendChunk(f1,f2,listener.manager)
                # if f2 == len(self.sounds[self.whichsound]):
                #     self.nextimportantframe = 0
                # else:
                #     self.nextimportantframe = f2
                if self.index >= len(self.sounds[self.whichsound]):
                    self.playing = False
            self.index += 1
        if self.index > len(self.sounds[self.whichsound]):
            if self.looping:
                self.index = 0
                self.playing = True
            else:
                self.done = True


    def start(self):
        self.playing = True
        self.index = 0

    def play(self):
        self.playing = True

    def pause(self):
        self.playing = False

    def finddelays(self,listener):

        if isinstance(listener,(Head)):
            distl = self.phys.dist(listener.physl)
            distr = self.phys.dist(listener.physr)

        elif isinstance(listener,(Ear)):
            distl = self.phys.dist(listener.phys)
            distr = self.phys.dist(listener.phys)

        dell = distl/SOS
        delr = distr/SOS

        return (dell, delr)



    def profile(self,listener):
        if self.index + 2*self.updatespeed > len(self.sounds[self.whichsound]):

            finalindex = len(self.sounds[self.whichsound])
            middleindex = (self.index + finalindex)//2
        else:
            middleindex = self.index + self.updatespeed
            finalindex = self.index + 2*self.updatespeed
        if finalindex-self.index < 10:
            pass
        else:
            sample = np.array(self.sounds[self.whichsound][self.index:finalindex])
            (samplel,sampler) = self.profiler.profile(sample,listener)

            delayl,delayr = self.finddelays(listener)
            offsetl,offsetr = int(delayl*SR),int(delayr*SR)
            #middle = middleindex-self.index
            if offsetr + finalindex < len(self.sounds[self.whichsound]):
                self.rsound[self.whichsound][self.index+offsetr:finalindex+offsetr] = sampler[:]
            else:
                residual = offsetr+finalindex-len(self.sounds[self.whichsound])
                self.rsound[self.whichsound][self.index+offsetr:] = sampler[:-residual]
            if offsetl + finalindex < len(self.sounds[self.whichsound]):
                self.lsound[self.whichsound][self.index+offsetl:finalindex+offsetl] = samplel[:]
            else:
                residual = offsetl + finalindex - len(self.sounds[self.whichsound])
                self.lsound[self.whichsound][self.index+offsetl:] = samplel[:-residual]


        # for i in range(self.index,middleindex):
        #     factor = (i-self.index)/(middleindex-self.index)
        #     self.lsound[self.whichsound][i] = self.lsound[self.whichsound][i] * (1 - factor) + samplel[i-self.index] * factor
        #     self.rsound[self.whichsound][i] = self.rsound[self.whichsound][i] * (1 - factor) + sampler[i-self.index] * factor


        # fig,ax = plt.subplots()
        # ax.plot(self.lsound[self.whichsound][int(finalindex*0.8):finalindex])
        # plt.show()






class Profiler:
    def __init__(self,phys):
        #phys is the physical object
        self.phys = phys
        self.isrectangle = isinstance(self.phys,RectPhysical)

    def invsquare(self,soundsample,ophys):
        distance = self.phys.dist(ophys)+self.phys.w0+ophys.w0
        scalefactor = (self.phys.w0/distance)**2
        newsample = soundsample*scalefactor
        return newsample

    '''def attenuateoverdistance(self,soundsample,ophys,substance = 'air'):
        distance = self.phys.dist(ophys)
        atco = physicsing.ac(substance)
        sf = physicsing.attenuate_scale_factor(atco,distance)
        newsample = ffting.attenuate_sample(soundsample,sf)
        return newsample

    def hrtf(self,soundsample,ophys):
        factor = ophys.how_obstructed_by_head(self.phys)



        newsample = ffting.triangleboostfreq(soundsample,2000,5000,2700,(factor)*17)



        return newsample

    def phasereverse(self,soundsample,ophys,mult):
         # if not ophys.is_infront(self.phys):
         #    return soundsample * -1
         # else:
         #     return soundsample
        bearing = ophys.get_relative_bearing(self.phys)
        newsample = ffting.phase_shift(soundsample,bearing*mult)
        return newsample'''

    def process(self,soundsample,ophys,mult,substance = 'air'):
        bearing = ophys.get_relative_bearing(self.phys)

        distance = self.phys.dist(ophys)
        atco = physicsing.ac(substance)
        sf = physicsing.attenuate_scale_factor(atco, distance)

        signal,N = ffting.open_fft_sample(soundsample)
        signal = ffting.attenuate_ffted(signal,N,sf)
        #signal = ffting.phase_shift_ffted(signal,N,bearing*mult)

        newsample = ffting.close_fft_sample(signal,N)
        # if ophys.is_infront(self.phys) and ophys.side == 'l':
        #     newsample *= -1


        return newsample

    def profile(self,sample,listener):
        if isinstance(listener,(Head)):
            samplel = sample
            samplel = self.invsquare(samplel,listener.physl)
            samplel = self.process(samplel,listener.physl,1/2)
            sampler = sample
            sampler = self.invsquare(sampler, listener.physr)
            sampler = self.process(sampler, listener.physr, -1 / 2)


        else:
            sample = self.invsquare(sample,listener.phys)
            sample = self.attenuateoverdistance(sample,listener.phys,'air')
            samplel = sample
            sampler = sample
        return (samplel,sampler)


class Ear:
    def __init__(self,phys,manager):
        self.phys = phys
        self.manager = manager
    def listen(self):
        self.manager.cycle()

class Head:
    def __init__(self,physhead,manager):
        self.physhead = physhead
        self.manager = manager
    def listen(self):
        self.manager.cycle()

    @property
    def physl(self):
        return self.physhead.lear

    @property
    def physr(self):
        return self.physhead.rear


def createHead(x,y,earwidth):
    '''

    Parameters
    ----------
    x : float, the x coordinate of the head's centre
    y : float, the y coordinate of the head's centre
    earwidth : float, the distance between the ears

    Returns
    -------
    A fully constructed head object with Physicals representing its centre and two ears as well as a built in AudioManager
    '''
    return Head(PhysHead(Physical(x,y,0,0),Physical(x-earwidth/2,y),Physical(x+earwidth/2,y)),AudioManager())

def createSounder(x,y,soundname,w0=0.3,started=True):
    thing =  Sounder(Physical(x,y,w0))
    thing.set_sound_as_file(soundname)
    return thing

#me = Ear(Physical(0,0),AudioManager())

#me = Head(PhysHead(Physical(0,0,0.3,0),Physical(-0.15,0),Physical(0.15,0)),AudioManager())

#waves = Sounder(Physical(1,0,5))

#waves.set_sound_as_file('nestednicewaves.wav')

'''time0 = 0
time1 = time.time()

while True:
    time0 = time.time()
    deltatime = time0 - time1


    waves.cycle(me)
    me.listen()

    time1 = time0
    '''