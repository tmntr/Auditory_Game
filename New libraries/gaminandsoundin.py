import pygame
import time
import random
import threading
import os

from spacing import Physical,PhysHead,RectPhysical
from gaming import Player,Switch,screensettings,Wall,Link,REALWIDTH,REALHEIGHT,MULTIPLIER
from sounding import Head,AudioManager,Sounder

#this class wraps the audio and game capabilities of the player into one
class User:
    def __init__(self,name):
        self.name = name
        self.eardist = 0.1
        self.phys = Physical(0,0, self.eardist,0)

        myphyshead = PhysHead(self.phys,self.eardist)

        self.head = Head(myphyshead,AudioManager())
        self.player = Player(self.head.physhead.centre)
    @property
    def left(self):
        return self.head.physhead.lear
    @property
    def right(self):
        return self.head.physhead.rear




class AudioSwitch:
    def __init__(self,phys,startstate):
        self.phys = phys
        self.sounder = Sounder(self.phys)
        self.gameObject = Switch(self.phys,startstate)

class AudioWall:
    def __init__(self,rectPhys):
        self.rectPhys = rectPhys
        self.sounder = Sounder(self.rectPhys)
        self.gameObject = Wall(self.rectPhys,self.sounder)


class Disembodied:
    def __init__(self,x,y,soundfile,looping,w0 = 0.005):
        self.phys = Physical(x,y,w0)
        self.sounder = Sounder(self.phys,looping)
        self.sounder.set_sound_as_file(soundfile)






class Game:
    def __init__(self,user):
        self.user = user
        self.sounders = []
        self.disembodiedsounds = []
        self.links = []
        self.running = True


    def update(self,keys,deltatime):
        for item in self.links:
            item.update(self)

        self.user.player.control(keys,deltatime)
        self.user.player.update(self.sounders,self)

        killlist = []
        for item in self.disembodiedsounds:
            if item.sounder.done:
                killlist.append(item)
        for item in killlist:
            self.disembodiedsounds.remove(item)


#        print(self.user.player.phys.y)

    def add_switch(self, x, y, startState, soundname):
        phys = Physical(x,y,0.3,0)
        switch = AudioSwitch(phys,startState)
        switch.sounder.set_sound_as_file(soundname,0,0.2)
        self.sounders.append(switch)

    def add_wall(self,x,y,w,h,soundname,alternatesoundname,startstate):
        rectPhys = RectPhysical(x,y,w,h,0.5)
        wall = AudioWall(rectPhys)
        wall.sounder.set_sound_as_file(soundname,0,0.5)
        wall.sounder.set_sound_as_file(alternatesoundname,1,0.5)
        wall.gameObject.rectPhys.colliding = startstate
        wall.gameObject.state = startstate
        self.sounders.append(wall)

    def plot_point(self,screen,x,y):


        apx = x + REALWIDTH / 2
        apy = -1 * y + REALHEIGHT / 2
        pygame.draw.circle(screen, 'blue', (apx * MULTIPLIER, apy * MULTIPLIER), 5)

    def one_time_play(self,x,y,soundname,w0 = 0.3):
        self.disembodiedsounds.append(Disembodied(x, y, soundname,False,w0))

    def add_disembodied_voice(self,x,y,soundname,w0=0.1):
        self.disembodiedsounds.append(Disembodied(x, y, soundname,True,w0))

    def draw(self,screen):

        screen.fill((255, 255, 255))
        self.user.player.draw(screen)
        self.plot_point(screen,self.user.left.x,self.user.left.y)
        self.plot_point(screen,self.user.right.x,self.user.right.y)

        for thing in self.sounders:
            thing.gameObject.draw(screen)
        for thing in self.disembodiedsounds:
            self.plot_point(screen,thing.phys.x,thing.phys.y)


    def sound(self):
        for thing in self.sounders:
            thing.sounder.cycle(self.user.head)
        for thing in self.disembodiedsounds:
            thing.sounder.cycle(self.user.head)
        self.user.head.listen()

    def link(self,index1,index2,invert):
        if index1 < len(self.sounders) and index2 < len(self.sounders):
            newlink = Link(self.sounders[index1].gameObject,self.sounders[index2].gameObject,self,invert)
            self.links.append(newlink)

def text_to_game(directory,game):
    '''

    Parameters
    ----------
    textfile

    Returns
    -------
    reads player position based only on 'player,x,y'
    reads wall positions based on 'wall,x,y,w,h,soundname'
    reads switch position based on 'switch,x,y,startstate,soundname,alternatesoundname(optional)'
    reads linked objects based on indices from the order they were created
    '''
    currentpath = os.getcwd()
    direct = os.path.join(currentpath,directory)
    file = os.path.join(direct,'setup.txt')
    with open(file,'r') as filey:
        for line in filey.readlines():
            liney = line.strip()
            contents = liney.split(',')
            if contents[0] == 'player':
                game.user.phys.x,game.user.phys.y = float(contents[1]),float(contents[2])
            elif contents[0] == 'wall':
                x = float(contents[1])
                y = float(contents[2])
                w = float(contents[3])
                h = float(contents[4])
                if len(contents) >= 6:
                    soundname = os.path.join(direct,contents[5])
                else:
                    soundname = 'defaultwall.wav'
                if len(contents) >= 7:
                    secondsoundname = os.path.join(direct,contents[6])
                    if len(contents) >= 8:
                        startstate = os.path.join(direct,contents[7])
                    else:
                        startstate = True
                else:
                    secondsoundname = 'defaultwalkwall.wav'
                    startstate = True

                game.add_wall(x,y,w,h,soundname,secondsoundname,startstate)

            elif contents[0] == 'switch':
                x = float(contents[1])
                y = float(contents[2])
                startstate = bool(contents[3])
                soundname = os.path.join(direct,contents[4])
                game.add_switch(x,y,startstate,soundname)
            elif contents[0] == 'link':
                index1 = int(contents[1])
                index2 = int(contents[2])
                if len(contents) >= 4:
                    invert = bool(contents[3])
                game.link(index1,index2,invert)
            elif contents[0] == 'disembodied':
                x = float(contents[1])
                y = float(contents[2])
                w0 = float(contents[3])
                soundname = os.path.join(direct,contents[4])
                game.add_disembodied_voice(x,y,soundname,w0)





pygame.init()

myScreen = pygame.display.set_mode(screensettings)

flynn = User("Flynn")

theGame = Game(flynn)

text_to_game('spaceship',theGame)

#theGame.add_switch(0.1, 0, True, 'nestednicewaves.wav')
# theGame.add_wall(-4,1,8,0.25,'nestednicewaves.wav')
# theGame.add_switch(-1,3,True,'wakingbirds.wav')

#theGame.add_disembodied_voice(0,-2,'wakingbirds.wav')

# theGame.one_time_play(0,0,"nestedpianoc.wav")
#
# theGame.one_time_play(0,-2,'rooster.wav')


def pygameCycle(game):
    time0 = 0
    time1 = time.time()
    timesincelastdraw = 0
    while game.running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                game.running = False
                pygame.quit()
        time1 = time.time()
        deltatime = time1 - time0


        keys = pygame.key.get_pressed()
        game.update(keys,deltatime)

        time0 = time1

        if keys[pygame.K_ESCAPE]:
            game.running = False
            pygame.quit()

        if timesincelastdraw > 1/10:
            game.draw(myScreen)
            pygame.display.flip()
            timesincelastdraw = 0
        else:
            timesincelastdraw += deltatime



        #pygame.event.pump()
        time.sleep(0.001)


def audioCycle(game):
    while game.running:
        game.sound()

#pygamecycler = threading.Thread(target=pygameCycle,args=(theGame,))
audiocycler = threading.Thread(target=audioCycle,args=(theGame,))

#pygamecycler.start()
audiocycler.start()


pygameCycle(theGame)