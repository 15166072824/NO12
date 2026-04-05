import random
import json
from copy import deepcopy

COLS, ROWS = 10, 20

COLORS = {
    'I': (0, 255, 255), 'O': (255, 255, 0), 'T': (128, 0, 128),
    'S': (0, 255, 0), 'Z': (255, 0, 0), 'J': (0, 0, 255), 'L': (255, 165, 0),
    'bg': (20, 20, 40), 'grid': (40, 40, 60), 'text': (255, 255, 255)
}

SHAPES = {
    'I': [[1,1,1,1]], 'O': [[1,1],[1,1]], 'T': [[0,1,0],[1,1,1]],
    'S': [[0,1,1],[1,1,0]], 'Z': [[1,1,0],[0,1,1]], 'J': [[1,0,0],[1,1,1]], 'L': [[0,0,1],[1,1,1]]
}

SRS = {
    'JLSTZ': [
        [(0,0),(-1,0),(-1,1),(0,-2),(-1,-2)],
        [(0,0),(1,0),(1,-1),(0,2),(1,2)],
        [(0,0),(1,0),(1,1),(0,-2),(1,-2)],
        [(0,0),(-1,0),(-1,-1),(0,2),(-1,2)]
    ],
    'I': [
        [(0,0),(-2,0),(1,0),(-2,-1),(1,2)],
        [(0,0),(0,-1),(0,1),(1,-1),(-1,1)],
        [(0,0),(2,0),(-1,0),(2,1),(-1,-2)],
        [(0,0),(0,1),(0,-1),(-1,1),(1,-1)]
    ]
}

class Singleton:
    _inst = {}
    def __new__(cls, *a, **kw):
        if cls not in cls._inst: cls._inst[cls] = super().__new__(cls)
        return cls._inst[cls]

class Grid(Singleton):
    def __init__(self):
        self.cells = [[None]*COLS for _ in range(ROWS)]
        self.clear()
    def clear(self):
        self.cells = [[None]*COLS for _ in range(ROWS)]
    def place(self, piece):
        for r,c in piece.cells():
            if 0<=r<ROWS and 0<=c<COLS: self.cells[r][c] = piece.color
    def valid(self, piece):
        for r,c in piece.cells():
            if r>=ROWS or c<0 or c>=COLS or (r>=0 and self.cells[r][c]): return False
        return True
    def lines(self):
        return [i for i,r in enumerate(self.cells) if all(r)]
    def clear_lines(self, lines):
        for i in lines:
            del self.cells[i]
            self.cells.insert(0, [None]*COLS)

class Piece:
    def __init__(self, typ, x=3, y=0):
        self.typ = typ
        self.shape = deepcopy(SHAPES[typ])
        self.x, self.y = x, y
        self.rot = 0
        self.color = COLORS[typ]
    def cells(self):
        return [(self.y+r, self.x+c) for r,row in enumerate(self.shape) for c,v in enumerate(row) if v]
    def move(self, dx, dy):
        self.x += dx; self.y += dy
    def rotate(self, dir=1):
        self.shape = [list(row) for row in zip(*self.shape[::-1])] if dir==1 else [list(row) for row in zip(*self.shape)[::-1]]
        self.rot = (self.rot+dir)%4
    def reset(self, typ):
        self.typ = typ; self.shape = deepcopy(SHAPES[typ])
        self.x, self.y = 3, 0; self.rot = 0; self.color = COLORS[typ]

class Bag(Singleton):
    def __init__(self):
        self.bag = []
        self.fill()
    def fill(self):
        self.bag = list(SHAPES.keys())
        random.shuffle(self.bag)
    def next(self):
        if not self.bag: self.fill()
        return self.bag.pop()

class Scorer(Singleton):
    def __init__(self):
        self.score = 0
        self.level = 1
        self.lines = 0
        self.combo = 0
        self.b2b = False
        self.high = self.load_high()
    def load_high(self):
        try:
            with open('save.json') as f: return json.load(f)['high']
        except: return 0
    def save_high(self):
        with open('save.json','w') as f: json.dump({'high':self.high},f)
    def add(self, lines, tspin=False, pcnt=0):
        base = {0:0,1:100,2:300,3:500,4:800}[lines]
        if tspin: base *= 2
        if self.b2b and lines>0: base = int(base*1.5)
        self.score += int(base * self.level * (1+self.combo*0.25) * (1+pcnt*0.1))
        if lines>0:
            self.combo += 1
            self.lines += lines
            self.level = self.lines//10 +1
            self.b2b = lines>=4 or tspin
        else:
            self.combo = 0
            self.b2b = False
        if self.score>self.high:
            self.high = self.score
            self.save_high()
    def drop(self, hard=False):
        self.score += 2 if hard else 1

class Particles(Singleton):
    def __init__(self):
        self.p = []
    def spawn(self, x,y,c,n=10):
        for _ in range(n):
            self.p.append({
                'x':x,'y':y,'vx':random.randint(-3,3),'vy':random.randint(-5,-1),
                'c':c,'s':random.randint(2,5),'life':30
            })
    def update(self):
        for i in self.p[:]:
            i['x']+=i['vx'];i['y']+=i['vy'];i['vy']+=0.2;i['life']-=1
            if i['life']<=0: self.p.remove(i)

class GameLogic:
    def __init__(self):
        self.grid = Grid()
        self.bag = Bag()
        self.scorer = Scorer()
        self.particles = Particles()
        self.cur = None
        self.next_p = None
        self.hold_p = None
        self.hold_used = False
        self.gravity = 1000
        self.last_grav = 0
        self.lock_t = 0
        self.lock_d = 500
        self.locking = False
        self.shake = 0
        self.powerup = None
        self.pwr_t = 0
        self.state = 'menu'
        self.setup()
    def setup(self):
        self.spawn()
    def spawn(self):
        self.cur = Piece(self.bag.next())
        self.next_p = self.bag.next()
        self.hold_p = None
        self.hold_used = False
        self.reset_lock()
        if not self.grid.valid(self.cur):
            self.state = 'gameover'
    def reset_lock(self):
        self.lock_t = 0
        self.locking = False
    def shadow(self):
        p = deepcopy(self.cur)
        while self.grid.valid(p): p.y+=1
        p.y-=1
        return p
    def try_rot(self, dir):
        old = deepcopy(self.cur.shape)
        self.cur.rotate(dir)
        typ = 'I' if self.cur.typ=='I' else 'JLSTZ'
        for dx,dy in SRS[typ][self.cur.rot%4]:
            self.cur.x+=dx;self.cur.y+=dy
            if self.grid.valid(self.cur):
                self.reset_lock()
                return True
            self.cur.x-=dx;self.cur.y-=dy
        self.cur.shape = old
        return False
    def is_tspin(self):
        if self.cur.typ!='T': return False
        cx,cy = self.cur.x+1,self.cur.y+1
        cnt = 0
        for dx,dy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
            nx,ny = cx+dx,cy+dy
            if ny<0 or nx<0 or nx>=COLS or (ny<ROWS and self.grid.cells[ny][nx]): cnt+=1
        return cnt>=3
    def place(self):
        tspin = self.is_tspin()
        self.grid.place(self.cur)
        lines = self.grid.lines()
        if lines:
            for i in lines:
                for j in range(COLS):
                    if self.grid.cells[i][j]:
                        self.particles.spawn(100+j*25,100+i*25,self.grid.cells[i][j])
            self.shake = 5
            self.grid.clear_lines(lines)
            self.scorer.add(len(lines),tspin)
            if random.random()<0.1:
                self.powerup = ['addline','clearline','slowdown'][random.randint(0,2)]
                self.pwr_t = 0
        else:
            self.scorer.add(0,tspin)
        self.spawn()
    def handle_menu(self, keys):
        if keys.get('start'):
            self.state='playing'
            self.grid.clear()
            self.scorer.score=0
            self.scorer.level=1
            self.scorer.lines=0
            self.setup()
        elif keys.get('quit'):
            return False
        return True
    def handle_gameover(self, keys):
        if keys.get('start'):
            self.state='menu'
        elif keys.get('quit'):
            return False
        return True
    def handle_playing(self, keys, now):
        if keys.get('pause'): self.state='paused'
        if keys.get('hold') and not self.hold_used:
            if self.hold_p:
                self.cur.reset(self.hold_p)
            else:
                self.spawn()
            self.hold_p = self.cur.typ
            self.hold_used = True
        if keys.get('left'):
            self.cur.x-=1
            if not self.grid.valid(self.cur): self.cur.x+=1
        if keys.get('right'):
            self.cur.x+=1
            if not self.grid.valid(self.cur): self.cur.x-=1
        if keys.get('down'):
            self.cur.y+=1
            if not self.grid.valid(self.cur): self.cur.y-=1
            else: self.scorer.drop()
        if keys.get('rotate'): self.try_rot(1)
        if keys.get('rotate_ccw'): self.try_rot(-1)
        if keys.get('hard_drop'):
            while self.grid.valid(self.cur): self.cur.y+=1
            self.cur.y-=1
            self.scorer.drop(hard=True)
            self.place()
        self.gravity = max(100, 1000-(self.scorer.level-1)*100)
        if now - self.last_grav >= self.gravity:
            self.cur.y+=1
            if not self.grid.valid(self.cur):
                self.cur.y-=1
                if not self.locking:
                    self.locking=True
                    self.lock_t=now
            else:
                self.reset_lock()
            self.last_grav=now
        if self.locking and now-self.lock_t>=self.lock_d:
            self.place()
        if self.powerup and now-self.pwr_t>5000:
            self.powerup=None
        return True
    def handle_paused(self, keys):
        if keys.get('pause'): self.state='playing'
        return True
    def update(self, keys, now):
        if self.state=='menu': return self.handle_menu(keys)
        elif self.state=='gameover': return self.handle_gameover(keys)
        elif self.state=='playing': return self.handle_playing(keys, now)
        elif self.state=='paused': return self.handle_paused(keys)
        return True
    def get_render_data(self):
        return {
            'state': self.state,
            'grid': self.grid.cells,
            'cur': self.cur,
            'shadow': self.shadow() if self.cur else None,
            'next_p': self.next_p,
            'hold_p': self.hold_p,
            'scorer': self.scorer,
            'particles': self.particles.p,
            'shake': self.shake,
            'powerup': self.powerup
        }
