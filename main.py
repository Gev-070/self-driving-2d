
import math
import pygame

# ---------------- Settings ----------------
WIDTH, HEIGHT = 900, 600
BG_COLOR = (235, 235, 225)
LINE_COLOR = (40, 40, 40)
CAR_COLOR = (220, 60, 50)
SENSOR_COLOR = (0, 120, 255)
FPS = 60
TURN_RATE = 4.0
START = (450, 115, 0)
SENSOR_DISTANCE = 25
SENSOR_ANGLES = [-40, -20, 0, 20, 40]
KP = 0.8

MAX_SPEED = 9.0
MIN_SPEED = 3.5


class Car:
    def __init__(self, x, y, heading):
        self.x = x
        self.y = y
        self.heading = heading
        self.speed = 5.0

    def move(self, steer):
        steer = max(-1.0, min(1.0, steer))
        self.heading += steer * TURN_RATE

        rad = math.radians(self.heading)
        self.x += math.cos(rad) * self.speed
        self.y += math.sin(rad) * self.speed

    def draw(self, screen):
        rad = math.radians(self.heading)

        nose = (
            self.x + math.cos(rad) * 14,
            self.y + math.sin(rad) * 14
        )

        left = (
            self.x + math.cos(rad + 2.5) * 10,
            self.y + math.sin(rad + 2.5) * 10
        )

        right = (
            self.x + math.cos(rad - 2.5) * 10,
            self.y + math.sin(rad - 2.5) * 10
        )

        pygame.draw.polygon(
            screen, CAR_COLOR, [nose, left, right]
        )


def make_track():
    track = pygame.Surface((WIDTH, HEIGHT))
    track.fill(BG_COLOR)

    pygame.draw.ellipse(
        track, LINE_COLOR, (100, 100, 700, 400), 30
    )

    return track


# ---------------- SENSE ----------------
def sensor_points(car):
    points = []

    for angle in SENSOR_ANGLES:
        rad = math.radians(car.heading + angle)

        sx = car.x + math.cos(rad) * SENSOR_DISTANCE
        sy = car.y + math.sin(rad) * SENSOR_DISTANCE

        points.append((sx, sy))

    return points


def read_sensors(car, track):
    return [
        on_line(track, sx, sy)
        for sx, sy in sensor_points(car)
    ]


# ---------------- THINK ----------------
last_steer = 0.0
last_error = 0.0


def brain(readings):
    global last_steer, last_error

    seen = [
        angle
        for angle, on in zip(SENSOR_ANGLES, readings)
        if on
    ]

    if not seen:
        return last_steer

    last_error = sum(seen) / len(seen)
    last_steer = KP * last_error

    return last_steer


# ---------------- Manual driving ----------------
def keyboard_steer():
    keys = pygame.key.get_pressed()

    if keys[pygame.K_LEFT]:
        return -1.0

    if keys[pygame.K_RIGHT]:
        return 1.0

    return 0.0


def on_line(track, x, y):
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return False

    r, g, b, _ = track.get_at((int(x), int(y)))

    return r + g + b < 300


# ---------------- MAIN ----------------
def main():
    global last_steer, last_error

    pygame.init()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Self-driving 2D car")

    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 24)

    track = make_track()
    car = Car(*START)

    autopilot = False
    adaptive_speed = True

    frames_off_line = 0
    steer = 0.0

    wobble = 0.0
    prev_steer = 0.0
    frames = 0

    lost_frames = 0
    line_lost = False

    laps = 0
    lap_frames = 0
    last_lap_time = None

    running = True

    while running:

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:

                if event.key == pygame.K_ESCAPE:
                    running = False

                elif event.key == pygame.K_a:
                    autopilot = not autopilot

                elif event.key == pygame.K_c:
                    adaptive_speed = not adaptive_speed

                    if not adaptive_speed and not line_lost:
                        car.speed = 5.0

                elif event.key == pygame.K_r:
                    car = Car(*START)

                    last_steer = 0.0
                    last_error = 0.0

                    frames_off_line = 0
                    wobble = 0.0
                    prev_steer = 0.0
                    frames = 0

                    lost_frames = 0
                    line_lost = False

                    laps = 0
                    lap_frames = 0
                    last_lap_time = None

                elif event.key == pygame.K_UP:
                    car.speed = min(15.0, car.speed + 0.5)

                elif event.key == pygame.K_DOWN:
                    car.speed = max(0.0, car.speed - 0.5)

        # SENSE
        readings = read_sensors(car, track)

        # Fail-safe
        if autopilot and not any(readings):
            lost_frames += 1

            if lost_frames >= 30:
                car.speed = 0.0
                line_lost = True

        elif not line_lost:
            lost_frames = 0

        # THINK
        steer = brain(readings) if autopilot else keyboard_steer()

        # Adaptive speed
        if autopilot and adaptive_speed and not line_lost:
            factor = min(1.0, abs(last_error) / 40.0)

            car.speed = (
                MAX_SPEED -
                factor * (MAX_SPEED - MIN_SPEED)
            )

        # ACT
        prev_x = car.x

        if not line_lost:
            car.move(steer)

        # Wobble
        wobble += abs(steer - prev_steer)
        prev_steer = steer
        frames += 1

        if not on_line(track, car.x, car.y):
            frames_off_line += 1

        # Lap detection
        if not line_lost:
            lap_frames += 1

            if prev_x < START[0] <= car.x and abs(car.y - START[1]) < 45:
                laps += 1
                last_lap_time = lap_frames / FPS
                lap_frames = 0

        # DRAW
        screen.blit(track, (0, 0))

        pygame.draw.line(
            screen,
            (0, 180, 0),
            (START[0], START[1] - 15),
            (START[0], START[1] + 15),
            3
        )

        car.draw(screen)

        for sx, sy in sensor_points(car):
            pygame.draw.circle(
                screen,
                SENSOR_COLOR,
                (int(sx), int(sy)),
                4
            )

        mode = "AUTOPILOT" if autopilot else "MANUAL"

        lap_str = (
            f"{last_lap_time:.2f}s"
            if last_lap_time is not None
            else "--"
        )

        curve_str = "ON" if adaptive_speed else "OFF"

        # SPEED DISPLAY
        line1 = (
            f"{mode}   "
            f"SPEED: {car.speed:.1f} px/frame   "
            f"STEER: {steer:+.2f}   "
            f"off line: {frames_off_line}"
        )

        line2 = (
            f"Laps: {laps}   "
            f"Last lap: {lap_str}   "
            f"Wobble: {wobble / frames:.3f}"
        )

        line3 = (
            f"Curve slowdown [C]: {curve_str}   "
            "[A] Autopilot   [R] Reset"
        )

        line4 = "[UP/DOWN] Speed   [ESC] Quit"

        screen.blit(
            font.render(line1, True, (20, 20, 20)),
            (12, 10)
        )

        screen.blit(
            font.render(line2, True, (20, 20, 20)),
            (12, 34)
        )

        screen.blit(
            font.render(line3, True, (90, 90, 90)),
            (12, 58)
        )

        screen.blit(
            font.render(line4, True, (90, 90, 90)),
            (12, 82)
        )

        if line_lost:
            warn = font.render(
                "LINE LOST: STOPPED",
                True,
                (200, 0, 0)
            )

            screen.blit(
                warn,
                (WIDTH // 2 - warn.get_width() // 2, HEIGHT // 2)
            )

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
