import cv2
import numpy as np
import math
import time
import threading
import os
import sys
import configparser
import mss
import pygame
import tkinter as tk
from ultralytics import YOLO

# ---------- 路径工具 ----------
def exe_dir():
    """获取 exe 或脚本所在目录"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def get_user_file(path):
    """
    获取用户自定义文件路径：
    1. 如果是绝对路径，直接返回
    2. 如果是相对路径，优先在 exe 同目录查找，没找到才回退到原始路径
    """
    if os.path.isabs(path):
        return path
    local_path = os.path.join(exe_dir(), path)
    if os.path.exists(local_path):
        return local_path
    return path

# ---------- 读取 INI 配置文件 ----------
def load_config():
    config = configparser.ConfigParser()
    ini_path = get_user_file("config.ini")
    if not os.path.exists(ini_path):
        print(f"❌ 未找到配置文件 config.ini！查找路径：{ini_path}")
        sys.exit(1)
    config.read(ini_path, encoding="utf-8")
    return config

config = load_config()

# 屏幕参数
SCREEN_WIDTH = config.getint("Screen", "width", fallback=2560)
SCREEN_HEIGHT = config.getint("Screen", "height", fallback=1440)
MAP_X1 = config.getint("Screen", "map_x1", fallback=24)
MAP_Y1 = config.getint("Screen", "map_y1", fallback=53)
MAP_X2 = config.getint("Screen", "map_x2", fallback=413)
MAP_Y2 = config.getint("Screen", "map_y2", fallback=442)

# 模型选择（直接读取 .pt 文件名）
MODEL_FILE = config.get("Model", "model_file", fallback="yolo11s.pt")

# 音频文件
ALARM_SOUND_INI = config.get("Audio", "alarm_file", fallback="警报.m4a")
ALARM_SOUND = get_user_file(ALARM_SOUND_INI)

# 检测参数
DETECTION_INTERVAL = config.getfloat("Detection", "interval", fallback=0.04)
ALARM_COOLDOWN = config.getfloat("Detection", "cooldown", fallback=1.2)
CONFIDENCE_LEVEL = config.getfloat("Detection", "confidence", fallback=0.5)
REQUIRE_CONSECUTIVE = config.getboolean("Detection", "require_consecutive", fallback=True)

# 设备与显示器
DEVICE = config.get("Device", "device", fallback="cuda:0")
MONITOR_INDEX = config.getint("Device", "monitor_index", fallback=0)

# 调试截图
SAVE_SCREENSHOTS = config.getboolean("Debug", "save_screenshots", fallback=False)
SAVE_DIR = config.get("Debug", "save_dir", fallback="detected_screenshots")

# ---------- 加载 YOLO 模型 ----------
model_path = get_user_file(MODEL_FILE)
if not os.path.exists(model_path):
    print(f"❌ 模型文件未找到：{model_path}")
    sys.exit(1)

model = YOLO(model_path)
if DEVICE.lower() != "cpu":
    model.to(DEVICE)

# ---------- 显示器偏移处理 ----------
def get_monitor_offset(monitor_index):
    if monitor_index == 0:
        return 0, 0
    with mss.mss() as sct:
        monitors = sct.monitors
        if monitor_index >= len(monitors):
            print(f"⚠️ 显示器索引 {monitor_index} 无效，回退到虚拟桌面")
            return 0, 0
        mon = monitors[monitor_index]
        return mon["left"], mon["top"]

offset_x, offset_y = get_monitor_offset(MONITOR_INDEX)
MAP_X1 += offset_x
MAP_X2 += offset_x
MAP_Y1 += offset_y
MAP_Y2 += offset_y

# ---------- 目录准备 ----------
if SAVE_SCREENSHOTS:
    os.makedirs(SAVE_DIR, exist_ok=True)

# 小地图中心
MAP_CX = (MAP_X2 - MAP_X1) / 2
MAP_CY = (MAP_Y2 - MAP_Y1) / 2

# ---------- 全局状态 ----------
running = True
latest_directions = []
missile_detected = False
last_alarm_time = 0
alarm_playing = False
last_save_time = 0

# ---------- 音频播放器初始化 ----------
pygame.mixer.init()

def start_alarm():
    global last_alarm_time, alarm_playing
    now = time.time()
    if now - last_alarm_time > ALARM_COOLDOWN:
        last_alarm_time = now
        try:
            pygame.mixer.music.load(ALARM_SOUND)
            pygame.mixer.music.play(-1)
            alarm_playing = True
        except Exception as e:
            print(f"⚠️ 播放音频失败: {e}")

def stop_alarm():
    global alarm_playing
    if alarm_playing:
        pygame.mixer.music.stop()
        alarm_playing = False

def save_detection_screenshot(frame):
    global last_save_time
    now = time.time()
    if now - last_save_time > 0.5:
        last_save_time = now
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(SAVE_DIR, f"detected_{timestamp}.png")
        cv2.imwrite(filename, frame)
        print(f"📸 已保存截图: {filename}")

# ---------- 检测线程 ----------
def detection_loop():
    global latest_directions, missile_detected
    sct = mss.mss()
    monitor = {
        "top": MAP_Y1,
        "left": MAP_X1,
        "width": MAP_X2 - MAP_X1,
        "height": MAP_Y2 - MAP_Y1
    }

    detection_streak = 0
    miss_streak = 0

    print("✅ 巡飞弹雷达已启动")
    print(f"🖥️ 推理设备：{DEVICE}，显示器索引：{MONITOR_INDEX}")
    print(f"🔊 警报音频：{ALARM_SOUND}")
    print(f"🧠 模型：{MODEL_FILE}")
    if REQUIRE_CONSECUTIVE:
        print("🔐 连续两帧确认模式：开启")
    if SAVE_SCREENSHOTS:
        print(f"📁 截图保存目录：{os.path.abspath(SAVE_DIR)}")

    while running:
        frame = np.array(sct.grab(monitor))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

        results = model(frame, verbose=False, conf=CONFIDENCE_LEVEL, device=DEVICE)

        directions = []
        for r in results:
            if r.boxes is not None:
                for box in r.boxes.xyxy:
                    x1, y1, x2, y2 = box.tolist()
                    cx = (x1 + x2) / 2
                    cy = (y1 + y2) / 2
                    dx = cx - MAP_CX
                    dy = cy - MAP_CY
                    angle = math.degrees(math.atan2(-dy, dx))
                    directions.append(angle % 360)

        latest_directions = directions
        detected_now = len(directions) > 0

        if detected_now:
            miss_streak = 0
            detection_streak += 1
        else:
            detection_streak = 0
            miss_streak += 1

        if not missile_detected:
            needed = 2 if REQUIRE_CONSECUTIVE else 1
            if detection_streak >= needed:
                start_alarm()
                missile_detected = True
        else:
            if miss_streak >= 2:
                stop_alarm()
                missile_detected = False

        if missile_detected and len(directions):
            print(f"🚀 发现巡飞弹：{len(directions)} 个，方向角：{[round(a,1) for a in directions]}")
            if SAVE_SCREENSHOTS:
                save_detection_screenshot(frame)

        time.sleep(DETECTION_INTERVAL)

# ---------- HUD 绘制线程 ----------
def create_hud_window():
    root = tk.Tk()
    root.title("MissileAlertHUD")
    root.geometry(f"{SCREEN_WIDTH}x{SCREEN_HEIGHT}+0+0")
    root.attributes("-topmost", True)
    root.attributes("-transparentcolor", "black")
    root.overrideredirect(True)
    root.config(bg="black")

    try:
        import ctypes
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        ctypes.windll.user32.SetWindowLongW(
            hwnd, -20,
            ctypes.windll.user32.GetWindowLongW(hwnd, -20) | 0x80000 | 0x20
        )
    except:
        pass

    canvas = tk.Canvas(root, width=SCREEN_WIDTH, height=SCREEN_HEIGHT,
                       bg="black", highlightthickness=0)
    canvas.pack()

    center_x = SCREEN_WIDTH // 2
    center_y = SCREEN_HEIGHT // 2

    def keep_on_top():
        root.lift()
        root.attributes("-topmost", True)
        root.after(200, keep_on_top)

    def draw_hud():
        canvas.delete("all")
        hud_radius = min(SCREEN_WIDTH, SCREEN_HEIGHT) // 6

        for angle in latest_directions:
            start_angle = angle - 15
            extent_angle = 30
            x1 = center_x - hud_radius
            y1 = center_y - hud_radius
            x2 = center_x + hud_radius
            y2 = center_y + hud_radius
            canvas.create_arc(
                x1, y1, x2, y2,
                start=start_angle,
                extent=extent_angle,
                style="arc",
                outline="red",
                width=5
            )

        if missile_detected:
            banner_width = 133
            banner_height = 20
            banner_x = (SCREEN_WIDTH - banner_width) // 2
            banner_y = SCREEN_HEIGHT * 3 // 4 - banner_height // 2
            canvas.create_rectangle(
                banner_x, banner_y,
                banner_x + banner_width, banner_y + banner_height,
                fill="red", outline="white", width=1
            )
            canvas.create_text(
                banner_x + banner_width // 2,
                banner_y + banner_height // 2,
                text="巡飞弹来袭",
                font=("微软雅黑", 14, "bold"),
                fill="white"
            )

        root.after(33, draw_hud)

    keep_on_top()
    draw_hud()
    root.mainloop()

# ---------- 主入口 ----------
if __name__ == "__main__":
    if not os.path.exists(ALARM_SOUND):
        print(f"⚠️ 警报音频文件未找到：{ALARM_SOUND}")

    det_thread = threading.Thread(target=detection_loop, daemon=True)
    det_thread.start()

    try:
        create_hud_window()
    except KeyboardInterrupt:
        running = False
        stop_alarm()
        print("\n✅ 已退出雷达")