import pygame, random, json, os, sys
from copy import deepcopy
from itertools import cycle

pygame.init()
pygame.mixer.init()

SCREEN_W, SCREEN_H = 400, 650
CELL = 25
COLS, ROWS = 10, 20
FPS = 60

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

BGM = ['sounds/bgm.mp3']
SFX = {
    'move': 'sounds/move.wav', 'rotate': 'sounds/rotate.wav', 'drop': 'sounds/drop.wav',
    'line': 'sounds/line.wav', 'tspin': 'sounds/tspin.wav', 'gameover': 'sounds/gameover.wav'
}

class Singleton:
    _inst = {}
    def __new__(cls, *a, **kw):
        if cls not in cls._inst: cls._inst[cls] = super().__new__(cls)
        return cls._inst[cls]

class Audio(Singleton):
    def __init__(self):
        self.bgm_vol = 0.5
        self.sfx_vol = 0.7
        try:
            pygame.mixer.music.load(BGM[0])
            pygame.mixer.music.set_volume(self.bgm_vol)
            pygame.mixer.music.play(-1)
        except: pass
    def play(self, name):
        try:
            s = pygame.mixer.Sound(SFX[name])
            s.set_volume(self.sfx_vol)
            s.play()
        except: pass

class Input(Singleton):
    def __init__(self):
        self.keys = {
            'left': pygame.K_LEFT, 'right': pygame.K_RIGHT, 'down': pygame.K_DOWN,
            'up': pygame.K_UP, 'drop': pygame.K_SPACE, 'hold': pygame.K_c, 'pause': pygame.K_p
        }
        self.repeat = {'left':100,'right':100,'down':50}
        self.last = {}
        for k in self.repeat: self.last[k] = 0
    def get(self):
        now = pygame.time.get_ticks()
        kd = pygame.key.get_pressed()
        out = {}
        for k,v in self.keys.items():
            if k == 'drop': out[k] = kd[v] and not kd['prev_'+k]
            else: out[k] = kd[v]
        for k in self.repeat:
            if out[k]:
                if now - self.last[k] >= self.repeat[k]:
                    out[k] = True
                    self.last[k] = now
                else: out[k] = False
            else: self.last[k] = now
        return out
    def load(self, d): self.keys.update(d)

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
    def draw(self, s):
        for i in self.p:
            pygame.draw.rect(s,i['c'],(i['x']-i['s']//2,i['y']-i['s']//2,i['s'],i['s']))

class Game:
    def __init__(self):
        self.s = pygame.display.set_mode((SCREEN_W,SCREEN_H))
        pygame.display.set_caption('Tetris')
        self.c = pygame.time.Clock()
        self.running = True
        self.state = 'menu'
        self.g = Grid()
        self.b = Bag()
        self.scr = Scorer()
        self.inp = Input()
        self.a = Audio()
        self.p = Particles()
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
        self.setup()
    def setup(self):
        self.spawn()
    def spawn(self):
        self.cur = Piece(self.b.next())
        self.next_p = self.b.next()
        self.hold_p = None
        self.hold_used = False
        self.reset_lock()
        if not self.g.valid(self.cur):
            self.state = 'gameover'
    def reset_lock(self):
        self.lock_t = pygame.time.get_ticks()
        self.locking = False
    def shadow(self):
        p = deepcopy(self.cur)
        while self.g.valid(p): p.y+=1
        p.y-=1
        return p
    def try_rot(self, dir):
        old = deepcopy(self.cur.shape)
        self.cur.rotate(dir)
        typ = 'I' if self.cur.typ=='I' else 'JLSTZ'
        for dx,dy in SRS[typ][self.cur.rot%4]:
            self.cur.x+=dx;self.cur.y+=dy
            if self.g.valid(self.cur):
                self.a.play('rotate')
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
            if ny<0 or nx<0 or nx>=COLS or (ny<ROWS and self.g.cells[ny][nx]): cnt+=1
        return cnt>=3
    def place(self):
        tspin = self.is_tspin()
        self.g.place(self.cur)
        self.a.play('drop')
        lines = self.g.lines()
        if lines:
            self.a.play('line')
            for i in lines:
                for j in range(COLS):
                    if self.g.cells[i][j]:
                        self.p.spawn(100+j*CELL,100+i*CELL,self.g.cells[i][j])
            self.shake = 5
            self.g.clear_lines(lines)
            self.scr.add(len(lines),tspin)
            if random.random()<0.1:
                self.powerup = ['addline','clearline','slowdown'][random.randint(0,2)]
                self.pwr_t = pygame.time.get_ticks()
        else:
            self.scr.add(0,tspin)
        self.spawn()
    def handle(self):
        keys = pygame.key.get_pressed()
        now = pygame.time.get_ticks()
        if self.state=='menu':
            if keys[pygame.K_RETURN]:
                self.state='playing'
                self.g.clear()
                self.scr.score=0
                self.scr.level=1
                self.scr.lines=0
                self.setup()
            elif keys[pygame.K_q]: self.running=False
        elif self.state=='gameover':
            self.a.play('gameover')
            if keys[pygame.K_RETURN]:
                self.state='menu'
            elif keys[pygame.K_q]: self.running=False
        elif self.state=='playing':
            if keys[pygame.K_p]: self.state='paused'
            if keys[pygame.K_c] and not self.hold_used:
                if self.hold_p:
                    self.cur.reset(self.hold_p)
                else:
                    self.spawn()
                self.hold_p = self.cur.typ
                self.hold_used = True
            if keys[pygame.K_LEFT]:
                self.cur.x-=1
                if not self.g.valid(self.cur): self.cur.x+=1
                else: self.a.play('move')
            if keys[pygame.K_RIGHT]:
                self.cur.x+=1
                if not self.g.valid(self.cur): self.cur.x-=1
                else: self.a.play('move')
            if keys[pygame.K_DOWN]:
                self.cur.y+=1
                if not self.g.valid(self.cur): self.cur.y-=1
                else: self.scr.drop()
            if keys[pygame.K_UP]: self.try_rot(1)
            if keys[pygame.K_x]: self.try_rot(-1)
            if keys[pygame.K_SPACE]:
                while self.g.valid(self.cur): self.cur.y+=1
                self.cur.y-=1
                self.scr.drop(hard=True)
                self.place()
            self.gravity = max(100, 1000-(self.scr.level-1)*100)
            if now - self.last_grav >= self.gravity:
                self.cur.y+=1
                if not self.g.valid(self.cur):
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
    def draw(self):
        s=self.s
        bg_surf = pygame.Surface((SCREEN_W, SCREEN_H))
        for y in range(SCREEN_H):
            shade = int(20 + (y / SCREEN_H) * 15)
            pygame.draw.line(bg_surf, (shade, shade, shade + 10), (0, y), (SCREEN_W, y))
        s.blit(bg_surf, (0, 0))
        if self.state=='menu':
            self.txt('TETRIS',50,(255,255,0),SCREEN_W//2,200)
            self.txt('Enter - Start',20,COLORS['text'],SCREEN_W//2,300)
            self.txt('Q - Quit',20,COLORS['text'],SCREEN_W//2,330)
            self.txt(f'High: {self.scr.high}',20,(255,215,0),SCREEN_W//2,400)
        elif self.state=='gameover':
            self.txt('GAME OVER',40,(255,0,0),SCREEN_W//2,250)
            self.txt(f'Score: {self.scr.score}',25,COLORS['text'],SCREEN_W//2,320)
            self.txt(f'High: {self.scr.high}',25,(255,215,0),SCREEN_W//2,360)
            self.txt('Enter - Menu',20,COLORS['text'],SCREEN_W//2,450)
        elif self.state=='paused':
            self.txt('PAUSED',40,(0,255,0),SCREEN_W//2,250)
            self.txt('P - Resume',20,COLORS['text'],SCREEN_W//2,320)
        elif self.state=='playing':
            ox,oy=100,50
            sh=self.shadow()
            sh_color = COLORS[sh.typ]
            sh_surface = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
            sh_surface.fill((*sh_color[:3], 40))
            sh_surface2 = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
            sh_surface2.fill((*sh_color[:3], 80))
            for r,c in sh.cells():
                x=ox+c*CELL;y=oy+r*CELL
                s.blit(sh_surface, (x, y))
                pygame.draw.rect(s, (*sh_color[:3], 100), (x+3, y+3, CELL-6, CELL-6), 2)
            for r,c in self.cur.cells():
                x=ox+c*CELL;y=oy+r*CELL
                pygame.draw.rect(s,self.cur.color,(x+1,y+1,CELL-2,CELL-2))
                pygame.draw.rect(s,(255,255,255),(x+2,y+2,CELL-4,3))
                pygame.draw.rect(s,(0,0,0,50),(x+CELL-5,y+CELL-5,3,3))
            for r in range(ROWS):
                for c in range(COLS):
                    x=ox+c*CELL;y=oy+r*CELL
                    pygame.draw.rect(s,COLORS['grid'],(x,y,CELL,CELL),1)
                    if self.g.cells[r][c]:
                        col = self.g.cells[r][c]
                        pygame.draw.rect(s,col,(x+1,y+1,CELL-2,CELL-2))
                        pygame.draw.rect(s,(255,255,255),(x+2,y+2,CELL-4,2))
                        pygame.draw.rect(s,(0,0,0,80),(x+CELL-4,y+CELL-4,3,3))
            self.draw_next(280,50)
            if self.hold_p: self.draw_hold(280,150)
            self.txt(f'Score: {self.scr.score}',20,COLORS['text'],280,250)
            self.txt(f'Level: {self.scr.level}',20,COLORS['text'],280,280)
            self.txt(f'Lines: {self.scr.lines}',20,COLORS['text'],280,310)
            if self.scr.combo>0:
                self.txt(f'Combo x{self.scr.combo}',20,(255,100,100),280,340)
            if self.powerup:
                self.txt(f'Power: {self.powerup}',15,(0,255,0),280,370)
        self.p.update()
        self.p.draw(s)
        if self.shake>0: self.shake-=1
        pygame.display.flip()
    def draw_next(self,x,y):
        s=self.s
        p=Piece(self.next_p)
        w=len(p.shape[0])*CELL
        h=len(p.shape)*CELL
        for r,c in p.cells():
            px=x+c*CELL+(50-w)//2
            py=y+r*CELL+(60-h)//2
            pygame.draw.rect(s,p.color,(px+1,py+1,CELL-2,CELL-2))
        self.txt('NEXT',15,(200,200,200),x+50,y-20)
    def draw_hold(self,x,y):
        s=self.s
        p=Piece(self.hold_p)
        w=len(p.shape[0])*CELL
        h=len(p.shape)*CELL
        for r,c in p.cells():
            px=x+c*CELL+(50-w)//2
            py=y+r*CELL+(60-h)//2
            pygame.draw.rect(s,p.color,(px+1,py+1,CELL-2,CELL-2))
        self.txt('HOLD',15,(200,200,200),x+50,y-20)
    def txt(self,t,sz,c,x,y):
        f=pygame.font.Font(None,sz)
        r=f.render(t,True,c)
        self.s.blit(r,(x-r.get_width()//2,y-r.get_height()//2))
    def run(self):
        while self.running:
            for e in pygame.event.get():
                if e.type==pygame.QUIT: self.running=False
            self.handle()
            self.draw()
            self.c.tick(FPS)
        pygame.quit()
        sys.exit()

if __name__=='__main__':
    g=Game()
    g.run()
