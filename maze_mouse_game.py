"""
=====================================================================
 MAZE MOUSE GAME  -  เกมหนูเดินเขาวงกฎ 30x30 ช่อง (v2)
=====================================================================
อัปเดตตามฟีดแบ็ก:

- เดิม: หนูรู้ "เส้นทางที่แก้ปัญหาแล้ว" ทั้งหมด (ใช้ BFS ผ่านกำแพงจริง
  ของเขาวงกฎ) แล้วเดินตามเส้นนั้นตรง ๆ  -> เท่ากับหนูมองเห็นเฉลย
  ทั้งเขาวงกฎล่วงหน้า ซึ่งไม่สมจริง

- ใหม่: หนู "ไม่เห็น" เขาวงกฎทั้งหมดและไม่เห็นชีสโดยตรง หนูรู้แค่
    1) กำแพงรอบตัวเอง ณ ช่องที่ยืนอยู่ (การรับรู้เฉพาะที่ - local sensing)
    2) "การกระจัด" (Displacement) คือเส้นตรง/ทิศทางตรงจากตัวเองไปยัง
       ชีส (ไม่สนใจกำแพง) เปรียบเหมือนกลิ่นหรือสัญชาตญาณที่บอกแนวโน้ม
       คร่าว ๆ ว่าชีสอยู่ทางไหน

  หนูใช้ 2 อย่างนี้ตัดสินใจเอง ณ ทางแยกแต่ละจุด โดยเลือกช่องที่เปิดอยู่
  (ไม่มีกำแพงกั้น) ที่ทำให้ "ระยะเส้นตรงไปชีส" สั้นลงมากที่สุดก่อนเสมอ
  (แนวโน้มกรีดี้ / Greedy heuristic) ถ้าเดินไปแล้วเจอทางตัน (ไม่มีช่อง
  ที่ยังไม่เคยไปให้เลือกต่อ) หนูจะ "ย้อนกลับ" (backtrack) ไปหาทางแยก
  ก่อนหน้าที่ยังมีช่องให้ลองเดินต่อ - นี่คืออัลกอริทึม DFS ที่มีการ
  จัดลำดับด้วย heuristic (คล้าย Greedy Best-First + Backtracking)
  ซึ่งรับประกันว่าจะเจอชีสในที่สุด (เพราะเขาวงกฎเป็น Perfect Maze
  ไม่มีวงวน) แต่ไม่ได้การันตีว่าจะเป็นเส้นทางสั้นที่สุดเป๊ะ ๆ เหมือน
  ก่อนหน้านี้ - สมจริงกว่าเดิม

- เส้น "การกระจัด" (เส้นตรงจากหนูไปชีส) จะถูกวาดให้เห็นตลอดเวลา
  (เส้นประสีส้ม) เพื่อให้เห็นว่าหนูใช้ข้อมูลอะไรเป็นแนวทาง แต่เส้นนี้
  "ไม่ใช่" เส้นทางเดินจริงเพราะมันทะลุกำแพงได้ (เป็นแค่ทิศทาง/ระยะ
  ตรง ไม่ใช่เฉลยเส้นทางในเขาวงกฎ)

- ยังคงมีการคำนวณ (ประเมินตัวเลือกทิศทางที่จะเดิน) เกิดขึ้นทุกครั้งที่
  หนูขยับ/ย้อนกลับ 1 ก้าว ซึ่งมากกว่า 5 ครั้งเสมอสำหรับกระดาน 30x30
  (จุด Start-Finish อยู่คนละมุม ระยะห่างขั้นต่ำคือ 58 ช่อง)

- มีตัวจับเวลารวม 3 นาที นับตั้งแต่เริ่มเดิน ถ้าหนูไปไม่ถึง Finish
  ภายในเวลานี้ -> Game Over (เป็นไปได้จริง เพราะหนูอาจหลงทางบ่อย
  จากการใช้ heuristic ที่ไม่รู้เส้นทางจริง)

วิธีเล่น:
   - กด SPACE เพื่อเริ่ม/หยุดพัก
   - กด R เพื่อสุ่มเขาวงกฎใหม่
   - กด ESC เพื่อออกจากเกม
=====================================================================
"""

import sys
import math
import random
import time
from collections import deque

import pygame

# --------------------------- CONFIG ---------------------------------
GRID_SIZE = 30                 # เขาวงกฎ 30 x 30 ช่อง
CELL_CM = 16                   # แต่ละช่องกว้าง 16 ซม. ในโลกจำลอง
CELL_PX = 18                   # ขนาดช่องบนหน้าจอ (พิกเซล)
MOUSE_RADIUS_PX = int(CELL_PX * 0.32)   # หนูตัวเล็กกว่า 1 ช่องเสมอ (<16 ซม.)

TIME_LIMIT_SEC = 3 * 60        # จำกัดเวลารวม 3 นาที
MOVE_DELAY_MS = 110            # หน่วงเวลาระหว่างการขยับ/ย้อนกลับแต่ละก้าว (ms)
MIN_COMPUTATIONS = 5           # ต้องมีการคำนวณเส้นทางไม่ต่ำกว่า 5 ครั้ง (เชิงโครงสร้าง)

UI_HEIGHT = 112
WINDOW_W = GRID_SIZE * CELL_PX
WINDOW_H = GRID_SIZE * CELL_PX + UI_HEIGHT

# สี
COLOR_BG = (250, 250, 245)
COLOR_WALL = (35, 35, 40)
COLOR_START = (80, 180, 90)
COLOR_FINISH_BG = (255, 244, 200)
COLOR_VISITED = (222, 232, 240)          # ช่องที่หนูเคยเดินผ่าน (breadcrumb)
COLOR_ROUTE = (175, 210, 250)            # เส้นทางที่หนูยืนอยู่ตอนนี้ (จาก start ถึงปัจจุบัน)
COLOR_DISPLACEMENT = (240, 120, 40)      # เส้นการกระจัด (เส้นตรงไปชีส) - เส้นประ
COLOR_MOUSE_BODY = (128, 122, 132)
COLOR_MOUSE_EAR = (214, 165, 174)
COLOR_MOUSE_TAIL = (110, 104, 114)
COLOR_TEXT = (25, 25, 25)
COLOR_CHEESE = (250, 202, 55)
COLOR_CHEESE_HOLE = (222, 170, 40)
COLOR_UI_BG = (232, 232, 226)
COLOR_WARN = (200, 60, 60)
COLOR_WIN = (40, 150, 80)

random.seed()

DX = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}


# ======================= MAZE (เขาวงกฎ) ==============================
class Cell:
    __slots__ = ("walls", "visited")

    def __init__(self):
        self.walls = {"N": True, "S": True, "E": True, "W": True}
        self.visited = False


def generate_maze(width, height):
    """
    สร้างเขาวงกฎแบบ Perfect Maze ด้วย Recursive Backtracker (DFS + stack)
    รับประกันว่าทุกช่องในตารางเชื่อมถึงกันหมด (Start<->Finish เดินถึงกันได้เสมอ)
    """
    grid = [[Cell() for _ in range(height)] for _ in range(width)]
    stack = [(0, 0)]
    grid[0][0].visited = True

    while stack:
        cx, cy = stack[-1]
        options = []
        for d, (dx, dy) in DX.items():
            nx, ny = cx + dx, cy + dy
            if 0 <= nx < width and 0 <= ny < height and not grid[nx][ny].visited:
                options.append((d, nx, ny))
        if options:
            d, nx, ny = random.choice(options)
            grid[cx][cy].walls[d] = False
            grid[nx][ny].walls[OPPOSITE[d]] = False
            grid[nx][ny].visited = True
            stack.append((nx, ny))
        else:
            stack.pop()
    return grid


def open_neighbors(grid, x, y):
    """คืนช่องข้างเคียงที่ไม่มีกำแพงกั้น (เดินไปได้ในทิศ เหนือ/ใต้/ซ้าย/ขวา)
    นี่คือข้อมูล "เฉพาะที่" (local) ที่หนูสามารถรับรู้ได้จริง ณ ตำแหน่งที่ยืนอยู่"""
    out = []
    for d, (dx, dy) in DX.items():
        if not grid[x][y].walls[d]:
            out.append((x + dx, y + dy))
    return out


def bfs_shortest_path(grid, start, goal):
    """
    ใช้ตรวจสอบตอน "สร้าง" เขาวงกฎเท่านั้น (ฝั่งระบบ/ผู้คุมเกม) เพื่อยืนยันว่า
    Start-Finish เชื่อมถึงกันได้จริงและมีระยะไม่สั้นเกินไป -- ฟังก์ชันนี้
    "ไม่ถูกใช้" โดยตัวหนูระหว่างเล่นเกม หนูไม่มีสิทธิ์เข้าถึงข้อมูลนี้
    """
    if start == goal:
        return [start]
    visited = {start}
    parent = {}
    q = deque([start])
    while q:
        cur = q.popleft()
        if cur == goal:
            break
        for nxt in open_neighbors(grid, *cur):
            if nxt not in visited:
                visited.add(nxt)
                parent[nxt] = cur
                q.append(nxt)
    if goal != start and goal not in parent:
        return None
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def build_valid_maze():
    """
    วนสร้างเขาวงกฎจนกว่า Start-Finish จะเชื่อมถึงกัน และเส้นทางสั้นที่สุด
    (ทางทฤษฎี) มีความยาว >= MIN_COMPUTATIONS ช่อง (สำหรับ 30x30 มุมตรงข้าม
    จะยาวอย่างน้อย 58 ช่องอยู่แล้ว จึงผ่านเงื่อนไขนี้แน่นอนเสมอ)
    """
    start = (0, 0)
    finish = (GRID_SIZE - 1, GRID_SIZE - 1)
    while True:
        grid = generate_maze(GRID_SIZE, GRID_SIZE)
        path = bfs_shortest_path(grid, start, finish)
        if path is not None and (len(path) - 1) >= MIN_COMPUTATIONS:
            return grid, start, finish


# =================== MOUSE DECISION (สมองของหนู) ======================
def euclid_dist(a, b):
    """ระยะ 'การกระจัด' (เส้นตรง) ระหว่างจุด a กับ b - ไม่สนใจกำแพงใด ๆ"""
    return math.hypot(b[0] - a[0], b[1] - a[1])


def mouse_decide_and_move(grid, stack, visited, finish):
    """
    หนูตัดสินใจก้าวต่อไปด้วยข้อมูลที่ตัวเองมีจริงเท่านั้น:
      1. ช่องเปิด (ไม่มีกำแพง) รอบตัว ณ ตำแหน่งปัจจุบัน
      2. ระยะ 'การกระจัด' เส้นตรงไปยังชีส ใช้เป็นแนวโน้ม/heuristic
         เพื่อเลือกว่าจะลองเดินไปทางไหนก่อน (ทางที่ทำให้ระยะเส้นตรง
         สั้นลงมากที่สุด จะถูกลองก่อน)
    ถ้าไม่มีช่องใหม่ให้ไปต่อ (ทางตัน) จะย้อนกลับ (backtrack)
    หนู "ไม่รู้" ว่าทางที่เลือกจะตันหรือไม่จนกว่าจะเดินไปเจอเอง

    การเรียกฟังก์ชันนี้ 1 ครั้ง = การคำนวณ (ประเมินตัวเลือก) ของหนู 1 ครั้ง
    คืนค่า stack ใหม่ (ตำแหน่งปัจจุบันคือ stack[-1])
    """
    current = stack[-1]
    if current == finish:
        return stack

    candidates = [n for n in open_neighbors(grid, *current) if n not in visited]

    if candidates:
        random.shuffle(candidates)                       # เผื่อระยะเท่ากัน -> สุ่ม tie-break
        candidates.sort(key=lambda c: euclid_dist(c, finish))
        best = candidates[0]                              # เลือกทางที่ 'ดูใกล้ชีสที่สุด'
        visited.add(best)
        stack.append(best)
    else:
        if len(stack) > 1:
            stack.pop()                                   # ทางตัน -> ย้อนกลับไปทางแยกก่อนหน้า
    return stack


# ======================= DRAWING (การวาดภาพ) =========================
def cell_to_px(x, y):
    return x * CELL_PX, y * CELL_PX + UI_HEIGHT


def cell_center_px(x, y):
    px, py = cell_to_px(x, y)
    return px + CELL_PX // 2, py + CELL_PX // 2


def draw_maze(screen, grid):
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            px, py = cell_to_px(x, y)
            c = grid[x][y]
            if c.walls["N"]:
                pygame.draw.line(screen, COLOR_WALL, (px, py), (px + CELL_PX, py), 2)
            if c.walls["S"]:
                pygame.draw.line(screen, COLOR_WALL, (px, py + CELL_PX), (px + CELL_PX, py + CELL_PX), 2)
            if c.walls["W"]:
                pygame.draw.line(screen, COLOR_WALL, (px, py), (px, py + CELL_PX), 2)
            if c.walls["E"]:
                pygame.draw.line(screen, COLOR_WALL, (px + CELL_PX, py), (px + CELL_PX, py + CELL_PX), 2)

    pygame.draw.rect(
        screen, COLOR_WALL,
        (0, UI_HEIGHT, GRID_SIZE * CELL_PX, GRID_SIZE * CELL_PX), 3
    )


def draw_visited(screen, visited, stack_set):
    """ช่องที่หนูเคยสำรวจแล้วทั้งหมด (รวมทางตันที่ย้อนกลับมาแล้ว)"""
    for (x, y) in visited:
        if (x, y) in stack_set:
            continue
        px, py = cell_to_px(x, y)
        pygame.draw.rect(screen, COLOR_VISITED, (px + 2, py + 2, CELL_PX - 4, CELL_PX - 4))


def draw_route(screen, stack):
    """เส้นทางที่หนูยืนอยู่ตอนนี้ (จาก Start ถึงตำแหน่งปัจจุบัน) - ไม่ใช่เฉลย
    เป็นแค่ 'รอยเท้า' ที่หนูเดินมาจริง ๆ ในตาที่ยังไม่ได้ย้อนกลับ"""
    for (x, y) in stack:
        px, py = cell_to_px(x, y)
        pygame.draw.rect(screen, COLOR_ROUTE, (px + 2, py + 2, CELL_PX - 4, CELL_PX - 4))


def draw_start_finish(screen, start, finish):
    sx, sy = cell_to_px(*start)
    pygame.draw.rect(screen, COLOR_START, (sx + 2, sy + 2, CELL_PX - 4, CELL_PX - 4), border_radius=3)

    fx, fy = cell_to_px(*finish)
    pygame.draw.rect(screen, COLOR_FINISH_BG, (fx + 1, fy + 1, CELL_PX - 2, CELL_PX - 2))
    cx, cy = cell_center_px(*finish)
    draw_cheese(screen, cx, cy)


def draw_cheese(screen, cx, cy):
    r = int(CELL_PX * 0.38)
    points = [(cx - r, cy + r * 0.6), (cx + r, cy + r * 0.6), (cx, cy - r)]
    pygame.draw.polygon(screen, COLOR_CHEESE, points)
    pygame.draw.circle(screen, COLOR_CHEESE_HOLE, (cx - 2, cy + 2), 2)
    pygame.draw.circle(screen, COLOR_CHEESE_HOLE, (cx + 3, cy + 4), 1)


def draw_dashed_line(surface, color, start_pos, end_pos, width=2, dash_len=6, gap_len=5):
    """วาดเส้นประ ใช้แทน 'เส้นการกระจัด' (เส้นตรง ไม่สนใจกำแพง) จากหนูไปชีส"""
    x1, y1 = start_pos
    x2, y2 = end_pos
    total = math.hypot(x2 - x1, y2 - y1)
    if total < 1e-6:
        return
    dx, dy = (x2 - x1) / total, (y2 - y1) / total
    dist = 0.0
    draw = True
    while dist < total:
        seg = dash_len if draw else gap_len
        seg_end = min(dist + seg, total)
        if draw:
            sx, sy = x1 + dx * dist, y1 + dy * dist
            ex, ey = x1 + dx * seg_end, y1 + dy * seg_end
            pygame.draw.line(surface, color, (sx, sy), (ex, ey), width)
        dist = seg_end
        draw = not draw


def draw_mouse(screen, pos, facing):
    x, y = pos
    px, py = cell_to_px(x, y)
    cx, cy = px + CELL_PX // 2, py + CELL_PX // 2
    r = MOUSE_RADIUS_PX

    fdx, fdy = DX.get(facing, (0, -1))

    tail_end = (cx - fdx * r * 2.0, cy - fdy * r * 2.0)
    pygame.draw.line(screen, COLOR_MOUSE_TAIL, (cx, cy), tail_end, 2)

    ear_off = r * 0.8
    pygame.draw.circle(screen, COLOR_MOUSE_EAR, (int(cx - ear_off), int(cy - ear_off * 0.4)), max(2, r // 2))
    pygame.draw.circle(screen, COLOR_MOUSE_EAR, (int(cx + ear_off * 0.2), int(cy - ear_off)), max(2, r // 2))

    pygame.draw.circle(screen, COLOR_MOUSE_BODY, (cx, cy), r)

    nose = (cx + fdx * r, cy + fdy * r)
    pygame.draw.circle(screen, (60, 55, 60), (int(nose[0]), int(nose[1])), 2)


def format_time(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def draw_ui(screen, font, big_font, state, elapsed, steps, computations, displacement):
    pygame.draw.rect(screen, COLOR_UI_BG, (0, 0, WINDOW_W, UI_HEIGHT))
    pygame.draw.line(screen, COLOR_WALL, (0, UI_HEIGHT), (WINDOW_W, UI_HEIGHT), 2)

    remaining = TIME_LIMIT_SEC - elapsed
    time_color = COLOR_WARN if remaining < 30 else COLOR_TEXT

    line1 = font.render(f"Time left: {format_time(remaining)}", True, time_color)
    line2 = font.render(f"Steps taken (incl. backtracks): {steps}", True, COLOR_TEXT)
    line3 = font.render(f"Mouse decisions/computations: {computations}  (min required: {MIN_COMPUTATIONS})", True, COLOR_TEXT)
    line4 = font.render(f"Displacement to cheese (straight line): {displacement:.1f} cells", True, COLOR_TEXT)
    line5 = font.render("Orange dashed line = displacement only (mouse's 'sense'), NOT the real walkable route", True, (90, 90, 90))

    screen.blit(line1, (10, 8))
    screen.blit(line2, (10, 30))
    screen.blit(line3, (240, 8))
    screen.blit(line4, (240, 30))
    screen.blit(line5, (10, 52))

    if state == "MENU":
        msg = big_font.render("Press SPACE to release the mouse into the maze", True, COLOR_TEXT)
        screen.blit(msg, (10, 76))
    elif state == "PAUSED":
        msg = big_font.render("PAUSED - SPACE to resume, R to reshuffle maze", True, COLOR_TEXT)
        screen.blit(msg, (10, 76))
    elif state == "RUNNING":
        msg = font.render("R = new maze   ESC = quit", True, COLOR_TEXT)
        screen.blit(msg, (10, 76))
    elif state == "WIN":
        msg = big_font.render("YOU WIN! The mouse found the cheese!  (R = play again)", True, COLOR_WIN)
        screen.blit(msg, (10, 76))
    elif state == "GAMEOVER":
        msg = big_font.render("GAME OVER - 3:00 time limit exceeded!  (R = try again)", True, COLOR_WARN)
        screen.blit(msg, (10, 76))


# ============================ MAIN LOOP ===============================
def new_game():
    grid, start, finish = build_valid_maze()
    return {
        "grid": grid,
        "start": start,
        "finish": finish,
        "pos": start,
        "facing": "S",
        "stack": [start],          # เส้นทางปัจจุบันที่หนูยืนอยู่ (start -> ปัจจุบัน)
        "visited": {start},        # ทุกช่องที่หนูเคยไปแล้ว (ความจำของหนู)
        "computations": 0,
        "steps": 0,
        "state": "MENU",
        "start_time": None,
        "elapsed": 0.0,
        "last_move_tick": 0,
    }


def main():
    pygame.init()
    pygame.display.set_caption("Maze Mouse v2 - เขาวงกฎ 30x30 (1 ช่อง = 16 ซม.)")
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas,arial", 10)
    big_font = pygame.font.SysFont("consolas,arial", 13, bold=True)

    game = new_game()

    running = True
    while running:
        now_tick = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    game = new_game()
                elif event.key == pygame.K_SPACE:
                    if game["state"] == "MENU":
                        game["state"] = "RUNNING"
                        game["start_time"] = time.time()
                        game["last_move_tick"] = now_tick
                    elif game["state"] == "RUNNING":
                        game["state"] = "PAUSED"
                    elif game["state"] == "PAUSED":
                        game["state"] = "RUNNING"
                        game["start_time"] = time.time() - game["elapsed"]

        # -------- update: หนูคิด+ขยับเองทีละก้าว ตามข้อมูลที่มันมีจริง --------
        if game["state"] == "RUNNING":
            game["elapsed"] = time.time() - game["start_time"]

            if game["elapsed"] >= TIME_LIMIT_SEC:
                game["state"] = "GAMEOVER"
            elif now_tick - game["last_move_tick"] >= MOVE_DELAY_MS:
                game["last_move_tick"] = now_tick
                grid = game["grid"]
                prev_pos = game["stack"][-1]

                game["stack"] = mouse_decide_and_move(
                    grid, game["stack"], game["visited"], game["finish"]
                )
                game["computations"] += 1
                new_pos = game["stack"][-1]

                if new_pos != prev_pos:
                    px, py = prev_pos
                    nx, ny = new_pos
                    if nx > px:
                        game["facing"] = "E"
                    elif nx < px:
                        game["facing"] = "W"
                    elif ny > py:
                        game["facing"] = "S"
                    elif ny < py:
                        game["facing"] = "N"
                    game["pos"] = new_pos
                    game["steps"] += 1

                if game["pos"] == game["finish"]:
                    game["state"] = "WIN"

        # ------------------------- draw / วาดภาพ -------------------------
        screen.fill(COLOR_BG)
        draw_maze(screen, game["grid"])

        stack_set = set(game["stack"])
        draw_visited(screen, game["visited"], stack_set)
        draw_route(screen, game["stack"])

        draw_start_finish(screen, game["start"], game["finish"])

        mouse_center = cell_center_px(*game["pos"])
        cheese_center = cell_center_px(*game["finish"])
        draw_dashed_line(screen, COLOR_DISPLACEMENT, mouse_center, cheese_center, width=2)

        draw_mouse(screen, game["pos"], game["facing"])

        displacement = euclid_dist(game["pos"], game["finish"])
        draw_ui(
            screen, font, big_font, game["state"],
            game["elapsed"], game["steps"], game["computations"], displacement
        )

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
