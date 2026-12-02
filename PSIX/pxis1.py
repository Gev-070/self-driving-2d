
import math
import random
import pygame

# ==========================================
# SETTINGS
# ==========================================

WIDTH, HEIGHT = 900, 650
FPS = 60

BG_COLOR = (235, 235, 225)
LINE_COLOR = (40, 40, 40)
CAR_COLOR = (220, 60, 50)
SENSOR_COLOR = (0, 120, 255)
OBSTACLE_COLOR = (220, 30, 30)

TURN_RATE = 4

START = (220, 150, 0)

# H: Sensors look further ahead
SENSOR_DISTANCE = 35
SENSOR_ANGLES = [-40, -20, 0, 20, 40]

# Brain controller
KP = 0.06

MAX_SPEED = 10
MIN_SPEED = 3

# F: Sensor noise probability
NOISE_PROBABILITY = 0.05

# F: Number of frames required to accept a new reading
FILTER_FRAMES = 3

# G: Obstacle sensor distance
OBSTACLE_DISTANCE = 45


# ==========================================
# TRACK
# ==========================================

TRACK_POINTS = [
    (180, 150),
    (700, 150),
    (700, 250),
    (560, 250),
    (560, 450),
    (700, 450),
    (700, 520),
    (180, 520),
    (180, 400),
    (340, 400),
    (340, 250),
    (180, 250)
]


def make_track():
    # Create the track surface
    track = pygame.Surface((WIDTH, HEIGHT))
    track.fill(BG_COLOR)

    # E: Draw a custom closed track with sharp corners
    pygame.draw.lines(
        track,
        LINE_COLOR,
        True,
        TRACK_POINTS,
        30
    )

    return track


# ==========================================
# CAR
# ==========================================

class Car:

    def __init__(self, x, y, heading):

        self.x = x
        self.y = y
        self.heading = heading

        self.speed = 5.0

    def move(self, steer):

        # Limit steering between -1 and 1
        steer = max(-1, min(1, steer))

        # Rotate the car
        self.heading += steer * TURN_RATE

        # Convert heading to radians
        angle = math.radians(self.heading)

        # Move forward
        self.x += math.cos(angle) * self.speed
        self.y += math.sin(angle) * self.speed

    def draw(self, screen):

        # Draw the car as a triangle
        angle = math.radians(self.heading)

        front = (
            self.x + math.cos(angle) * 17,
            self.y + math.sin(angle) * 17
        )

        left = (
            self.x + math.cos(angle + 2.5) * 12,
            self.y + math.sin(angle + 2.5) * 12
        )

        right = (
            self.x + math.cos(angle - 2.5) * 12,
            self.y + math.sin(angle - 2.5) * 12
        )

        pygame.draw.polygon(
            screen,
            CAR_COLOR,
            [front, left, right]
        )


# ==========================================
# TRACK DETECTION
# ==========================================

def on_line(track, x, y):

    # Check screen boundaries
    if x < 0 or x >= WIDTH or y < 0 or y >= HEIGHT:
        return False

    # Check whether the pixel belongs to the track
    color = track.get_at((int(x), int(y)))

    return sum(color[:3]) < 300


# ==========================================
# SENSORS
# ==========================================

def sensor_points(car):

    points = []

    # Calculate the position of every sensor
    for angle in SENSOR_ANGLES:

        direction = math.radians(car.heading + angle)

        x = car.x + math.cos(direction) * SENSOR_DISTANCE
        y = car.y + math.sin(direction) * SENSOR_DISTANCE

        points.append((x, y))

    return points


def read_sensors(car, track):

    readings = []

    # Read all five sensors
    for x, y in sensor_points(car):

        readings.append(on_line(track, x, y))

    return readings


# ==========================================
# F: NOISY SENSORS
# ==========================================

def add_sensor_noise(readings):

    noisy_readings = []

    # Randomly flip each sensor reading with 5% probability
    for reading in readings:

        if random.random() < NOISE_PROBABILITY:
            reading = not reading

        noisy_readings.append(reading)

    return noisy_readings


def filter_sensors(readings, filter_state):

    filtered = []

    # Accept a new reading only after it repeats
    # for three consecutive frames
    for i, reading in enumerate(readings):

        if reading == filter_state["candidate"][i]:

            filter_state["count"][i] += 1

        else:

            filter_state["candidate"][i] = reading
            filter_state["count"][i] = 1

        if filter_state["count"][i] >= FILTER_FRAMES:

            filter_state["stable"][i] = reading

        filtered.append(filter_state["stable"][i])

    return filtered


def create_filter_state():

    return {
        "candidate": [False] * len(SENSOR_ANGLES),
        "count": [0] * len(SENSOR_ANGLES),
        "stable": [False] * len(SENSOR_ANGLES)
    }


# ==========================================
# BRAIN
# ==========================================

last_error = 0
last_steer = 0


def brain(readings):

    global last_error, last_steer

    active_angles = []

    # Find which sensors detect the track
    for i, reading in enumerate(readings):

        if reading:

            active_angles.append(SENSOR_ANGLES[i])

    # If no sensor sees the track, keep previous steering
    if not active_angles:

        return last_steer

    # Calculate the average sensor angle
    last_error = sum(active_angles) / len(active_angles)

    # Calculate steering using proportional control
    last_steer = KP * last_error

    return last_steer


# ==========================================
# C: ADAPTIVE SPEED
# ==========================================

def calculate_speed(error):

    # Small error means the car is well aligned
    # Large error means the car needs to slow down

    speed = MAX_SPEED - abs(error) * 0.15

    # Keep speed within allowed limits
    speed = max(MIN_SPEED, min(MAX_SPEED, speed))

    return speed


# ==========================================
# G: OBSTACLE DETECTION
# ==========================================

OBSTACLE = pygame.Rect(650, 150, 25, 25)


def obstacle_detected(car):

    # Check several points straight ahead of the car
    # to detect the red obstacle

    angle = math.radians(car.heading)

    for distance in range(10, OBSTACLE_DISTANCE + 1, 5):

        x = car.x + math.cos(angle) * distance
        y = car.y + math.sin(angle) * distance

        if OBSTACLE.collidepoint(x, y):

            return True

    return False


# ==========================================
# MANUAL CONTROL
# ==========================================

def keyboard_steer():

    keys = pygame.key.get_pressed()

    if keys[pygame.K_LEFT]:
        return -1

    if keys[pygame.K_RIGHT]:
        return 1

    return 0


# ==========================================
# DRAW SENSORS
# ==========================================

def draw_sensors(screen, car, readings):

    points = sensor_points(car)

    for i, point in enumerate(points):

        color = SENSOR_COLOR

        if readings[i]:
            color = (0, 200, 0)

        pygame.draw.circle(
            screen,
            color,
            (int(point[0]), int(point[1])),
            5
        )


# ==========================================
# D: LAP TIMER
# ==========================================

def draw_text(screen, font, text, x, y):

    image = font.render(text, True, (20, 20, 20))
    screen.blit(image, (x, y))


# ==========================================
# MAIN
# ==========================================

def main():

    global last_error, last_steer

    pygame.init()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Autonomous Car")

    clock = pygame.time.Clock()

    font = pygame.font.SysFont("Arial", 20)

    track = make_track()

    car = Car(*START)

    # Autopilot settings
    autopilot = True
    obstacle_enabled = True

    # Sensor filter state
    filter_state = create_filter_state()

    # Fail-safe settings
    lost_frames = 0
    line_lost = False

    # Lap timer variables
    lap_count = 0
    last_lap_time = 0
    lap_start_time = pygame.time.get_ticks()

    previous_x = car.x

    # Wobble measurement
    wobble = 0

    running = True

    while running:

        clock.tick(FPS)

        # ======================================
        # EVENTS
        # ======================================

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    running = False

                # Toggle autopilot
                if event.key == pygame.K_a:
                    autopilot = not autopilot

                # Toggle obstacle sensor
                if event.key == pygame.K_b:
                    obstacle_enabled = not obstacle_enabled

                # Reset car and counters
                if event.key == pygame.K_r:

                    car = Car(*START)

                    filter_state = create_filter_state()

                    lost_frames = 0
                    line_lost = False

                    lap_count = 0
                    last_lap_time = 0
                    lap_start_time = pygame.time.get_ticks()

                    previous_x = car.x

                    last_error = 0
                    last_steer = 0
                    wobble = 0

        keys = pygame.key.get_pressed()

        # Manual speed control
        if not autopilot:

            if keys[pygame.K_UP]:
                car.speed = min(MAX_SPEED, car.speed + 0.1)

            if keys[pygame.K_DOWN]:
                car.speed = max(MIN_SPEED, car.speed - 0.1)

        # ======================================
        # SENSORS
        # ======================================

        raw_readings = read_sensors(car, track)

        # F: Add random sensor errors
        noisy_readings = add_sensor_noise(raw_readings)

        # F: Filter the sensor errors
        readings = filter_sensors(
            noisy_readings,
            filter_state
        )

        # ======================================
        # FAIL-SAFE
        # ======================================

        if not any(readings):

            lost_frames += 1

        else:

            lost_frames = 0

        if lost_frames >= 30:

            line_lost = True

        # ======================================
        # G: OBSTACLE CHECK
        # ======================================

        obstacle = False

        if obstacle_enabled:

            obstacle = obstacle_detected(car)

        # ======================================
        # AUTOPILOT BRAIN
        # ======================================

        if autopilot and not line_lost and not obstacle:

            steer = brain(readings)

            # C: Automatically change speed
            car.speed = calculate_speed(abs(last_error))

        elif autopilot:

            # Stop when an obstacle is detected
            # or when the track is lost
            steer = 0

            car.speed = 0

        else:

            steer = keyboard_steer()

        # ======================================
        # MOVE CAR
        # ======================================

        car.move(steer)

        # ======================================
        # D: LAP DETECTION
        # ======================================

        # Detect crossing of the start line
        if (
            previous_x < START[0] <= car.x
            and abs(car.y - START[1]) < 20
            and car.heading < 45
            and car.heading > -45
        ):

            lap_count += 1

            current_time = pygame.time.get_ticks()

            last_lap_time = (
                current_time - lap_start_time
            ) / 1000

            lap_start_time = current_time

        previous_x = car.x

        # ======================================
        # WOBBLE MEASUREMENT
        # ======================================

        wobble += abs(steer)

        # ======================================
        # DRAW
        # ======================================

        screen.blit(track, (0, 0))

        # Draw start position
        pygame.draw.line(
            screen,
            (0, 180, 0),
            (START[0], START[1] - 15),
            (START[0], START[1] + 15),
            4
        )

        # Draw obstacle
        pygame.draw.rect(
            screen,
            OBSTACLE_COLOR,
            OBSTACLE
        )

        # Draw car
        car.draw(screen)

        # Draw sensors
        draw_sensors(screen, car, readings)

        # Draw information
        current_time = pygame.time.get_ticks()

        current_lap_time = (
            current_time - lap_start_time
        ) / 1000

        draw_text(
            screen, font,
            f"Speed: {car.speed:.1f}",
            20, 20
        )

        draw_text(
            screen, font,
            f"Autopilot: {'ON' if autopilot else 'OFF'}",
            20, 50
        )

        draw_text(
            screen, font,
            f"Lap count: {lap_count}",
            20, 80
        )

        draw_text(
            screen, font,
            f"Last lap: {last_lap_time:.2f} sec",
            20, 110
        )

        draw_text(
            screen, font,
            f"Current lap: {current_lap_time:.2f} sec",
            20, 140
        )

        draw_text(
            screen, font,
            f"Obstacle sensor: {'ON' if obstacle_enabled else 'OFF'}",
            20, 170
        )

        draw_text(
            screen, font,
            f"Line lost: {'YES' if line_lost else 'NO'}",
            20, 200
        )

        draw_text(
            screen, font,
            f"Wobble: {wobble:.1f}",
            20, 230
        )

        if obstacle:

            draw_text(
                screen, font,
                "OBSTACLE DETECTED - STOPPED",
                300, 30
            )

        if line_lost:

            draw_text(
                screen, font,
                "TRACK LOST - PRESS R",
                300, 60
            )

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
