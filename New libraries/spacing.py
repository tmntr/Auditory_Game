import math
import random

#PHYSICAL IMPORTANT THINGS
#1: All angles in radians please.
#2: North is +y
#3: East is +x


#Creating a class that will allow basic spatial operations and comparisons to be made
class Physical:
    def __init__(self,x,y,w0=0.01,d=None,side = None):
        self.x = x
        self.y = y

        self.w0 = w0
        #will always be positive
        self.direction = d#%2*math.pi
        self.side = side

    #Function to find cartesian distance between 2 objects
    def dist(self,op):
        if isinstance(op,Physical):
            dx = self.x - op.x
            dy = self.y - op.y
            return (dx**2 + dy**2)**0.5
        elif isinstance(op,RectPhysical):
            return op.dist(self)

    def disttopoint(self,x,y):
        dx = self.x - x
        dy = self.y - y
        return (dx**2 + dy**2)**0.5

    #N.B. this should ideally only be used with physical objects with directions.
    #Used to
    def get_bearing(self,op):

        if isinstance(op,RectPhysical):
            ox,oy = op.findNearestPoint(self)
        else:
            ox = op.x
            oy = op.y
        dx = ox - self.x
        dy = oy - self.y
        return math.atan2(dx,dy)

    def get_bearing_to_point(self,x,y):
        dx = self.x - x
        dy = self.y - y
        return math.atan2(dx,dy)

    def rotate(self,amount):
        self.direction += amount
        self.direction %= (2*math.pi)

    def moveabs(self,dx,dy):
        self.x += dx
        self.y += dy

    def movepolar(self,dforward,dright):
        self.moveabs(dright*math.cos(self.direction),dright*math.sin(self.direction))
        self.moveabs(dforward*math.sin(self.direction),dforward*math.cos(self.direction))

    #returns the angle bearing of the Other Physical taking the current physical's facing as north
    def get_relative_bearing(self,op):
        theta = 0
        bearing = self.get_bearing(op)
        theta = (bearing-self.direction)%(2*math.pi)
        return theta


    #Works out as a boolean whether another Physical is overall in front of this one
    def is_infront(self,op):
        if math.cos(self.get_relative_bearing(op)) > 0:
            return True
        else:
            return False

    #returns on a scale of -1 to 1 how "in front" the other Physical is: will be useful when ears begin to implement HRTFs
    def how_in_front(self,op):
        return math.cos(self.get_relative_bearing(op))

    def how_obstructed_by_head(self,op):
        bearing = self.get_relative_bearing(op)
        sideways = 0

        if self.side == "l":

            sideways = max([0,math.sin(bearing)])
            if random.randint(1,10) == 1 and isinstance(op,Physical):
                print(f"{bearing},{sideways}")
        else:
            sideways =  max([0,-math.sin(bearing)])
        #sideways = abs(math.sin(bearing))
        frontness = (1+self.how_in_front(op))/2
        factor = 1-sideways**2
        if frontness < 0:
            factor *= frontness

        '''if random.randint(1, 50) == 1:
            print(f"frontness: {frontness}, sideways: {sideways}")'''

        return factor


class RectPhysical:
    def __init__(self,x,y,w,h,w0=0.3):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.w0 = w0
        self.colliding = True

    def vertices(self):
        x_coords = [self.x,self.x+self.w]
        y_coords = [self.y,self.y+self.h]
        points = []
        for x in x_coords:
            for y in y_coords:
                points.append((x,y))
        return points

    def withinx(self,op):
        return self.x < op.x < self.x+self.w

    def withiny(self,op):
        return self.y < op.y < self.y+self.h

    def findNearestPoint(self,op):
        if self.withinx(op):
            if self.withiny(op):
                return self.geddoudahere(op)
            else:
                if op.y > self.y + self.h:
                    return (op.x,self.y+self.h)
                else:
                    return (op.x,self.y)
        else:
            if self.withiny(op):
                if op.x > self.x + self.w:
                    return (self.x + self.w, op.y)
                else:
                    return (self.x, op.y)
            else:
                min = math.inf
                minindex = -1
                for i in range(4):
                    opdist = op.disttopoint(*self.vertices()[i])
                    if opdist < min:
                        minindex = i
                        min = opdist
                return self.vertices()[minindex]

    def dist(self, op):
        if self.withinx(op) and self.withiny(op):

            return 0
        else:
            return op.disttopoint(*self.findNearestPoint(op))

    def geddoudahere(self,op):
        '''

        Parameters
        ----------
        op: another Physical object that the rectangle wishes to displace from inside itself

        Returns
        -------
        nothing, but it does move the op to the closest position on one of the rectangle's edges. If this is called every frame, it should stop a player's physical from entering, effectively providing collision
        '''


        x = op.x+0
        y = op.y+0
        w0 = op.w0*1.5+0

        disttobottom = abs(y-self.y)
        disttotop = abs(y-self.y-self.h)
        disttoleft = abs(x-self.x)
        disttoright = abs(x-self.x-self.w)

        left = disttoleft<disttoright
        up = disttotop<disttobottom

        if left and up:
            if disttoleft > disttotop:
                y = self.y+self.h+w0
            else:
                x = self.x-w0
        elif left:
            if disttoleft > disttobottom:
                y = self.y-w0
            else:
                x = self.x-w0
        elif up:
            if disttoright > disttotop:
                y = self.y+self.h+w0
            else:
                x = self.x+self.w+w0
        else:
            if disttoright > disttobottom:
                y = self.y-w0
            else:
                x = self.x+self.w+w0
        return (x,y)




class PhysHead:
    def __init__(self,centre,eardist):
        self.centre = centre
        self.eardistance = eardist



    def rotate(self,amount):
        self.direction += amount
        self.direction %= 2*math.pi

    @property
    def direction(self):
        return self.centre.direction

    @property
    def lear(self):
        leardistance = self.eardistance
        learbearing = -math.pi/2
        xcoord = self.centre.x + leardistance*math.sin(learbearing+self.direction)
        ycoord = self.centre.y + leardistance*math.cos(learbearing+self.direction)


        return Physical(xcoord,ycoord,0.02,self.direction,'l')

    @property
    def rear(self):
        reardistance = self.eardistance
        rearbearing = math.pi/2
        xcoord = self.centre.x + reardistance * math.sin(rearbearing + self.direction)
        ycoord = self.centre.y + reardistance * math.cos(rearbearing+self.direction)

        return Physical(xcoord, ycoord, 0.02, self.direction,'r')


if __name__ == '__main__':
    rectangle = RectPhysical(0,0,4,2)
    point = Physical(5,3)
    print(rectangle.findNearestPoint(point))