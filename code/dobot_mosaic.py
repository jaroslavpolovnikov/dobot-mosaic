"""
DOBOT MG400 — Mosaic Builder V2

Новая чистая версия.

Основные изменения:
- базовый размер плитки: 5 x 4 мм;
- безопасная траектория:
    SAFE_TURN_POSE -> HIGH_TRAVEL -> TARGET;
- укладка без поворота плитки:
    одинаковый R у всех точек мозаики;
- вакуум как в Blockly:
    DO2 ON -> взять;
    DO2 OFF -> DO1 ON -> пауза -> DO1 OFF;
- debug stop после каждого движения;
- логирование в терминал и файл.
"""

import socket
import time
import logging
from datetime import datetime
from typing import Tuple


# ============================================================
# USER PARAMETERS
# ============================================================

ROBOT_IP = "192.168.1.6"

# Размер массива мозаики
MOSAIC_COUNT_X = 10
MOSAIC_COUNT_Y = 2

# Размер плитки
TILE_SIZE_X_MM = 20
TILE_SIZE_Y_MM = 20

# Шов
SEAM_MM = 3

# Шаг между центрами
STEP_X_MM = TILE_SIZE_X_MM + SEAM_MM
STEP_Y_MM = TILE_SIZE_Y_MM + SEAM_MM

# Рабочее поле
MAX_FIELD_X_MM = 380
MAX_FIELD_Y_MM = 180

# Толщина плитки
TILE_THICKNESS_MM = 3.0

# Зазор при укладке
PLACE_CLEARANCE_MM = 0.5

# Количество цветовых станций
COLOR_SLOTS_COUNT = 1

# Скорость
SPEED_FACTOR = 100

# Debug mode
DEBUG_PAUSE_AFTER_MOVE = False

# TCP timeout
TCP_TIMEOUT_SEC = 5.0


# ============================================================
# POSES
# ============================================================

Pose = Tuple[float, float, float, float]


# Домашняя точка
HOME_POSE: Pose = (350.0, 0.0, 80.0, 0.0)

# Безопасная точка для поворота вокруг J1
SAFE_TURN_POSE: Pose = (250.0, 0.0, 75.0, 0.0)

# Высота общей безопасной траектории для слота и переходов через центр.
# Это старая логика: сначала прижались к центру, потом вышли на высокую точку.
SLOT_TRAVEL_Z = 75.0

# Для зоны укладки мозаики нужна отдельная более низкая высота, 
# потому что на большой высоте робот может не дотянуться до дальней точки.
PLACE_TRAVEL_CLEARANCE_MM = 10.0
PLACE_TRAVEL_Z = None  # будет рассчитано после TOP_LEFT_TILE_CENTER

# Левая верхняя дальняя точка мозаики
# R фиксирован — плитки кладём без поворота
TOP_LEFT_TILE_CENTER: Pose = (300, 300.0, 18.5, 322)
#(300, 300.0, 18.5, 254.55)

# Базовая точка станции
BASE_SLOT_POSE: Pose = (25.37, -386.7, -110.9, 236)

# Высота безопасного прохода только для зоны укладки.
# Формула: Z стола в зоне мозаики + толщина плитки + 10 мм.
PLACE_TRAVEL_Z = TOP_LEFT_TILE_CENTER[2] + TILE_THICKNESS_MM + PLACE_TRAVEL_CLEARANCE_MM

# Цветовые станции
COLOR_SLOTS = [
    BASE_SLOT_POSE,
    BASE_SLOT_POSE,
    BASE_SLOT_POSE,
    BASE_SLOT_POSE,
    BASE_SLOT_POSE,
]


# ============================================================
# IO
# ============================================================

# IO как в рабочем Python-тесте:
# DO(2,1) — вакуум ON
# DO(2,0) — вакуум OFF
# DO(1,1) — выдув ON
# DO(1,0) — выдув OFF
# ON/OFF в TCP у нас не работает, поэтому используем только 1/0.
VACUUM_DO = 2
BLOW_DO = 1

VACUUM_ON_DELAY = 0.2
BLOW_DELAY = 0.3


# ============================================================
# LOGGING
# ============================================================

LOG_FILE = f"mosaic_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("mosaic")


# ============================================================
# DOBOT TCP
# ============================================================

class DobotMG400:

    def __init__(self, ip: str):
        self.ip = ip

        self.dashboard = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.motion = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    def connect(self):

        self.dashboard.settimeout(TCP_TIMEOUT_SEC)
        self.motion.settimeout(TCP_TIMEOUT_SEC)

        self.dashboard.connect((self.ip, 29999))
        self.motion.connect((self.ip, 30003))

    def close(self):
        self.motion.close()
        self.dashboard.close()

    def dashboard_cmd(self, cmd: str):

        logger.info(f"DASH > {cmd}")

        self.dashboard.send((cmd + "\n").encode())

        response = self.dashboard.recv(1024).decode(errors="ignore")

        logger.info(f"DASH < {response.strip()}")

        return response

    def motion_cmd(self, cmd: str):

        logger.info(f"MOVE > {cmd}")

        self.motion.send((cmd + "\n").encode())

    def sync(self):

        self.dashboard_cmd("Sync()")

    def debug_pause(self, label: str, pose: Pose):

        if not DEBUG_PAUSE_AFTER_MOVE:
            return

        logger.info(f"DEBUG STOP: {label} -> {pose}")

        input("Press ENTER to continue...")

    def movj(self, pose: Pose):

        x, y, z, r = pose

        self.motion_cmd(
            f"MovJ({x},{y},{z},{r},0,0)"
        )

        self.sync()

        self.debug_pause("MovJ", pose)

    def movl(self, pose: Pose):

        x, y, z, r = pose

        self.motion_cmd(
            f"MovL({x},{y},{z},{r},0,0)"
        )

        self.sync()

        self.debug_pause("MovL", pose)

    def do(self, index: int, value: int):

        # Проверено на роботе: работает именно 1/0.
        # DO(index,ON/OFF) в TCP-режиме у нас не работает.
        self.dashboard_cmd(f"DO({index},{value})")

        self.sync()


# ============================================================
# HELPERS
# ============================================================


def validate_workspace():

    required_x = (MOSAIC_COUNT_X - 1) * STEP_X_MM
    required_y = (MOSAIC_COUNT_Y - 1) * STEP_Y_MM

    logger.info(f"Required X: {required_x}")
    logger.info(f"Required Y: {required_y}")

    if required_x > MAX_FIELD_X_MM:
        raise ValueError("Mosaic too large by X")

    if required_y > MAX_FIELD_Y_MM:
        raise ValueError("Mosaic too large by Y")



def get_place_pose(col: int, row: int) -> Pose:

    base_x, base_y, base_z, base_r = TOP_LEFT_TILE_CENTER

    # Направление массива:
    # - начали сверху/дальше от робота и идём вниз ближе к руке -> X уменьшается;
    # - начали слева и идём к центру координат -> Y уменьшается.
    x = base_x - row * STEP_Y_MM
    y = base_y - col * STEP_X_MM

    z = (
        base_z
        + TILE_THICKNESS_MM
        + PLACE_CLEARANCE_MM
    )

    return (x, y, z, base_r)



def high_pose_over(target_pose: Pose, travel_z: float) -> Pose:

    x, y, _z, r = target_pose

    return (x, y, travel_z, r)



def safe_move_to(robot: DobotMG400, target_pose: Pose, travel_z: float):

    high_pose = high_pose_over(target_pose, travel_z)

    robot.movj(SAFE_TURN_POSE)

    robot.movj(high_pose)

    robot.movl(target_pose)



def safe_return(robot: DobotMG400, target_pose: Pose, travel_z: float):

    high_pose = high_pose_over(target_pose, travel_z)

    robot.movj(high_pose)

    robot.movj(SAFE_TURN_POSE)



def vacuum_on(robot: DobotMG400):

    logger.info("VACUUM ON")

    robot.do(VACUUM_DO, 1)

    time.sleep(VACUUM_ON_DELAY)



def release_tile(robot: DobotMG400):

    logger.info("VACUUM OFF")

    robot.do(VACUUM_DO, 0)

    time.sleep(0.1)

    logger.info("BLOW ON")

    robot.do(BLOW_DO, 1)

    time.sleep(BLOW_DELAY)

    logger.info("BLOW OFF")

    robot.do(BLOW_DO, 0)


# ============================================================
# MAIN
# ============================================================


def log_motion_plan():
    """
    До начала движения записывает все расчетные точки в лог.
    Это нужно, чтобы проверить координаты до того, как робот начнет ходить.
    """
    logger.info("================ MOTION PLAN START ================")
    logger.info(f"MOSAIC_COUNT_X={MOSAIC_COUNT_X}")
    logger.info(f"MOSAIC_COUNT_Y={MOSAIC_COUNT_Y}")
    logger.info(f"TILE_SIZE_X_MM={TILE_SIZE_X_MM}")
    logger.info(f"TILE_SIZE_Y_MM={TILE_SIZE_Y_MM}")
    logger.info(f"SEAM_MM={SEAM_MM}")
    logger.info(f"STEP_X_MM={STEP_X_MM}")
    logger.info(f"STEP_Y_MM={STEP_Y_MM}")
    logger.info("Array direction: X decreases by row, Y decreases by col")
    logger.info(f"TOP_LEFT_TILE_CENTER={TOP_LEFT_TILE_CENTER}")
    logger.info(f"BASE_SLOT_POSE={BASE_SLOT_POSE}")
    logger.info(f"SAFE_TURN_POSE={SAFE_TURN_POSE}")
    logger.info(f"SLOT_TRAVEL_Z={SLOT_TRAVEL_Z}")
    logger.info(f"PLACE_TRAVEL_Z={PLACE_TRAVEL_Z}")
    logger.info(f"HOME_POSE={HOME_POSE}")

    for row in range(MOSAIC_COUNT_Y):
        for col in range(MOSAIC_COUNT_X):
            slot_pose = COLOR_SLOTS[0]
            slot_high = high_pose_over(slot_pose, SLOT_TRAVEL_Z)

            place_pose = get_place_pose(col, row)
            place_high = high_pose_over(place_pose, PLACE_TRAVEL_Z)

            logger.info(
                "PLAN CELL "
                f"row={row} col={col} | "
                f"slot_high={slot_high} | "
                f"slot_pose={slot_pose} | "
                f"place_high={place_high} | "
                f"place_pose={place_pose}"
            )

    logger.info("================ MOTION PLAN END ==================")


def run_mosaic(robot: DobotMG400):

    validate_workspace()

    log_motion_plan()

    robot.dashboard_cmd("ClearError()")

    robot.dashboard_cmd("EnableRobot()")

    robot.dashboard_cmd(f"SpeedFactor({SPEED_FACTOR})")

    robot.movj(HOME_POSE)

    for row in range(MOSAIC_COUNT_Y):

        for col in range(MOSAIC_COUNT_X):

            logger.info(
                f"CELL row={row} col={col}"
            )

            slot_pose = COLOR_SLOTS[0]

            place_pose = get_place_pose(col, row)

            logger.info(f"PLACE POSE: {place_pose}")

            # взять плитку
            safe_move_to(robot, slot_pose, SLOT_TRAVEL_Z)

            vacuum_on(robot)

            safe_return(robot, slot_pose, SLOT_TRAVEL_Z)

            # положить плитку
            safe_move_to(robot, place_pose, PLACE_TRAVEL_Z)

            release_tile(robot)

            safe_return(robot, place_pose, PLACE_TRAVEL_Z)

    robot.movj(HOME_POSE)


if __name__ == "__main__":

    logger.info("PROGRAM START")
    logger.info(f"Tile size: {TILE_SIZE_X_MM} x {TILE_SIZE_Y_MM} mm")
    logger.info(f"Step: X={STEP_X_MM}, Y={STEP_Y_MM}")
    logger.info(f"BASE_SLOT_POSE: {BASE_SLOT_POSE}")
    logger.info(f"SLOT_TRAVEL_Z: {SLOT_TRAVEL_Z}")
    logger.info(f"PLACE_TRAVEL_Z: {PLACE_TRAVEL_Z}")

    robot = DobotMG400(ROBOT_IP)

    try:

        robot.connect()

        logger.info("ROBOT CONNECTED")

        run_mosaic(robot)

    except Exception as e:

        logger.exception(f"PROGRAM FAILED: {e}")

    finally:

        logger.info("CLOSING CONNECTIONS")

        robot.close()
