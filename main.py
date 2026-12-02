
import math
import pygame

# ---------------- Settings ----------------

WIDTH, HEIGHT = 900, 600  # Set the window width and height
BG_COLOR = (235, 235, 225)  # Set the background color
LINE_COLOR = (40, 40, 40)  # Set the track line color
CAR_COLOR = (220, 60, 50)  # Set the car color
SENSOR_COLOR = (0, 120, 255)  # Set the sensor color

FPS = 60  # Set the maximum frames per second
TURN_RATE = 4.0  # Define how many degrees the car turns per frame
START = (450, 115, 0)  # Define the starting position and heading

SENSOR_DISTANCE = 25  # Set the distance between the car center and sensors
SENSOR_ANGLES = [-40, -20, 0, 20, 40]  # Define the five sensor angles

KP = 0.06  # Define the proportional controller gain

MAX_SPEED = 11.0  # Set the maximum adaptive speed
MIN_SPEED = 6.5  # Set the minimum adaptive speed


# ---------------- CAR CLASS ----------------

class Car:

    def __init__(self, x, y, heading):
        # Initialize the car's position, direction, and speed
        self.x = x
        self.y = y
        self.heading = heading
        self.speed = 5.0

    def move(self, steer):
        # Limit the steering value between -1 and +1
        steer = max(-1.0, min(1.0, steer))

        # Update the car's heading based on the steering value
        self.heading += steer * TURN_RATE

        # Convert the heading angle from degrees to radians
        rad = math.radians(self.heading)

        # Calculate the car's new position
        self.x += math.cos(rad) * self.speed
        self.y += math.sin(rad) * self.speed

    def draw(self, screen):
        # Calculate the car's direction in radians
        rad = math.radians(self.heading)

        # Calculate the front point of the car
        nose = (
            self.x + math.cos(rad) * 14,
            self.y + math.sin(rad) * 14
        )

        # Calculate the left rear point of the car
        left = (
            self.x + math.cos(rad + 2.5) * 10,
            self.y + math.sin(rad + 2.5) * 10
        )

        # Calculate the right rear point of the car
        right = (
            self.x + math.cos(rad - 2.5) * 10,
            self.y + math.sin(rad - 2.5) * 10
        )

        # Draw the car as a triangle
        pygame.draw.polygon(
            screen, CAR_COLOR, [nose, left, right]
        )


# ---------------- TRACK CREATION ----------------

def make_track():
    # Create a separate surface for the track
    track = pygame.Surface((WIDTH, HEIGHT))

    # Fill the surface with the background color
    track.fill(BG_COLOR)

    # Draw an elliptical track
    pygame.draw.ellipse(
        track, LINE_COLOR, (100, 100, 700, 400), 30
    )

    # Return the completed track surface
    return track


# ---------------- SENSE ----------------

def sensor_points(car):
    # Create an empty list to store sensor coordinates
    points = []

    # Calculate the position of each sensor
    for angle in SENSOR_ANGLES:

        # Calculate the sensor direction in radians
        rad = math.radians(car.heading + angle)

        # Calculate the sensor X and Y coordinates
        sx = car.x + math.cos(rad) * SENSOR_DISTANCE
        sy = car.y + math.sin(rad) * SENSOR_DISTANCE

        # Store the sensor coordinates
        points.append((sx, sy))

    # Return all five sensor positions
    return points


def read_sensors(car, track):
    # Check whether each sensor is detecting the dark track
    return [
        on_line(track, sx, sy)
        for sx, sy in sensor_points(car)
    ]


# ---------------- THINK ----------------

last_steer = 0.0  # Store the previous steering value
last_error = 0.0  # Store the latest sensor error


def brain(readings):
    # Allow the function to update global variables
    global last_steer, last_error

    # Get the angles of all sensors detecting the track
    seen = [
        angle
        for angle, on in zip(SENSOR_ANGLES, readings)
        if on
    ]

    # If no sensor detects the track, keep the previous steering
    if not seen:
        return last_steer

    # Calculate the average angle of the detected sensors
    last_error = sum(seen) / len(seen)

    # Calculate the steering value using proportional control
    last_steer = KP * last_error

    # Return the steering decision
    return last_steer


# ---------------- MANUAL DRIVING ----------------

def keyboard_steer():
    # Get the currently pressed keyboard keys
    keys = pygame.key.get_pressed()

    # Steer left when the left arrow is pressed
    if keys[pygame.K_LEFT]:
        return -1.0

    # Steer right when the right arrow is pressed
    if keys[pygame.K_RIGHT]:
        return 1.0

    # Keep the steering straight when no key is pressed
    return 0.0


# ---------------- TRACK DETECTION ----------------

def on_line(track, x, y):
    # Check whether the given coordinates are inside the window
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return False

    # Read the RGB color of the specified pixel
    r, g, b, _ = track.get_at((int(x), int(y)))

    # Return True if the pixel belongs to the dark track
    return r + g + b < 300


# ---------------- MAIN FUNCTION ----------------

def main():
    # Allow the main function to update global variables
    global last_steer, last_error

    # Initialize the Pygame library
    pygame.init()

    # Create the game window
    screen = pygame.display.set_mode((WIDTH, HEIGHT))

    # Set the window title
    pygame.display.set_caption("Self-driving 2D car")

    # Create the game clock and text font
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, 24)

    # Create the track and initialize the car
    track = make_track()
    car = Car(*START)

    # Initialize the driving modes
    autopilot = False
    adaptive_speed = True

    # Initialize steering and track monitoring variables
    frames_off_line = 0
    steer = 0.0

    # Initialize wobble measurement variables
    wobble = 0.0
    prev_steer = 0.0
    frames = 0

    # Initialize the fail-safe system variables
    lost_frames = 0
    line_lost = False

    # Initialize lap counting variables
    laps = 0
    lap_frames = 0
    last_lap_time = None

    # Keep the simulation running
    running = True

    while running:

        # Process keyboard and window events
        for event in pygame.event.get():

            # Close the application when the window is closed
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:

                # Exit the application using Escape
                if event.key == pygame.K_ESCAPE:
                    running = False

                # Toggle autonomous driving on and off
                elif event.key == pygame.K_a:
                    autopilot = not autopilot

                # Toggle adaptive speed control
                elif event.key == pygame.K_c:
                    adaptive_speed = not adaptive_speed

                    # Set a constant speed when adaptive speed is disabled
                    if not adaptive_speed and not line_lost:
                        car.speed = 5.0

                # Reset the car and all simulation variables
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

                # Increase the car's speed
                elif event.key == pygame.K_UP:
                    car.speed = min(15.0, car.speed + 0.5)

                # Decrease the car's speed
                elif event.key == pygame.K_DOWN:
                    car.speed = max(0.0, car.speed - 0.5)

        # ---------------- SENSE ----------------

        # Read the current sensor values
        readings = read_sensors(car, track)

        # ---------------- FAIL-SAFE ----------------

        # Count frames when no sensor detects the track during autopilot
        if autopilot and not any(readings):
            lost_frames += 1

            # Stop the car if the track is lost for 30 consecutive frames
            if lost_frames >= 30:
                car.speed = 0.0
                line_lost = True

        # Reset the lost frame counter when the track is detected again
        elif not line_lost:
            lost_frames = 0

        # ---------------- THINK ----------------

        # Choose between autonomous and manual steering
        steer = brain(readings) if autopilot else keyboard_steer()

        # ---------------- ADAPTIVE SPEED ----------------

        # Adjust speed automatically based on the detected track error
        if autopilot and adaptive_speed and not line_lost:

            # Calculate the curve factor from the absolute sensor error
            factor = min(1.0, abs(last_error) / 40.0)

            # Reduce speed when the detected error becomes larger
            car.speed = (
                MAX_SPEED -
                factor * (MAX_SPEED - MIN_SPEED)
            )

        # ---------------- ACT ----------------

        # Store the previous X coordinate for lap detection
        prev_x = car.x

        # Move the car if the track has not been lost
        if not line_lost:
            car.move(steer)

        # ---------------- WOBBLE MEASUREMENT ----------------

        # Measure the change between current and previous steering
        wobble += abs(steer - prev_steer)

        # Store the current steering value for the next frame
        prev_steer = steer

        # Count the total number of frames
        frames += 1

        # Count frames when the car center is outside the track
        if not on_line(track, car.x, car.y):
            frames_off_line += 1

        # ---------------- LAP DETECTION ----------------

        # Update the lap frame counter while the track is not lost
        if not line_lost:
            lap_frames += 1

            # Detect when the car crosses the start line
            if prev_x < START[0] <= car.x and abs(car.y - START[1]) < 45:

                # Increase the lap count
                laps += 1

                # Calculate the last lap time in seconds
                last_lap_time = lap_frames / FPS

                # Reset the lap frame counter
                lap_frames = 0

        # ---------------- DRAW ----------------

        # Draw the track background
        screen.blit(track, (0, 0))

        # Draw the green start/finish line
        pygame.draw.line(
            screen,
            (0, 180, 0),
            (START[0], START[1] - 15),
            (START[0], START[1] + 15),
            3
        )

        # Draw the car on the screen
        car.draw(screen)

        # Draw all five sensors as blue circles
        for sx, sy in sensor_points(car):
            pygame.draw.circle(
                screen,
                SENSOR_COLOR,
                (int(sx), int(sy)),
                4
            )

        # Determine the current driving mode
        mode = "AUTOPILOT" if autopilot else "MANUAL"

        # Format the last lap time for display
        lap_str = (
            f"{last_lap_time:.2f}s"
            if last_lap_time is not None
            else "--"
        )

        # Display whether adaptive speed is enabled
        curve_str = "ON" if adaptive_speed else "OFF"

        # Prepare the first dashboard line with driving information
        line1 = (
            f"{mode}   "
            f"SPEED: {car.speed:.1f} px/frame   "
            f"STEER: {steer:+.2f}   "
            f"off line: {frames_off_line}"
        )

        # Prepare the second dashboard line with lap and wobble data
        line2 = (
            f"Laps: {laps}   "
            f"Last lap: {lap_str}   "
            f"Wobble: {wobble / frames:.3f}"
        )

        # Prepare the third dashboard line with control instructions
        line3 = (
            f"Curve slowdown [C]: {curve_str}   "
            "[A] Autopilot   [R] Reset"
        )

        # Prepare the fourth dashboard line with speed instructions
        line4 = "[UP/DOWN] Speed   [ESC] Quit"

        # Render and display the first dashboard line
        screen.blit(
            font.render(line1, True, (20, 20, 20)),
            (12, 10)
        )

        # Render and display the second dashboard line
        screen.blit(
            font.render(line2, True, (20, 20, 20)),
            (12, 34)
        )

        # Render and display the third dashboard line
        screen.blit(
            font.render(line3, True, (90, 90, 90)),
            (12, 58)
        )

        # Render and display the fourth dashboard line
        screen.blit(
            font.render(line4, True, (90, 90, 90)),
            (12, 82)
        )

        # Display a warning when the car loses the track
        if line_lost:
            warn = font.render(
                "LINE LOST: STOPPED",
                True,
                (200, 0, 0)
            )

            # Place the warning in the center of the window
            screen.blit(
                warn,
                (WIDTH // 2 - warn.get_width() // 2, HEIGHT // 2)
            )

        # Update the display with the new frame
        pygame.display.flip()

        # Maintain the target frame rate
        clock.tick(FPS)

    # Shut down Pygame when the simulation ends
    pygame.quit()


# Run the main function when this file is executed directly
if __name__ == "__main__":
    main()

