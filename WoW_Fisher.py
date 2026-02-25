import pyaudio
import numpy as np
import time
import random
from gpiozero import AngularServo

# Parameters for audio detection
CHUNK = 1024  # Number of audio samples per frame
RATE = 44100  # Sample rate in Hz
THRESHOLD = 5000  # Peak amplitude threshold for triggering action
COOLDOWN_SECONDS = 5  # Time to wait after triggering
COOLDOWN_IGNORE_SECONDS = 4  # Time to ignore sound after casting or reeling in
TIMEOUT_SECONDS = 30  # Time to wait before restarting fishing if no sound is detected

# Random delay parameters
REEL_DELAY_MIN = 0  # Min delay (seconds) before reeling in after sound
REEL_DELAY_MAX = 2  # Max delay (seconds) before reeling in after sound
CAST_DELAY_MIN = 0  # Min delay (seconds) before re-casting after reel
CAST_DELAY_MAX = 2  # Max delay (seconds) before re-casting after reel

# AFK break parameters
AFK_INTERVAL_MIN = 30 * 60  # Min time (seconds) between AFK breaks
AFK_INTERVAL_MAX = 60 * 60  # Max time (seconds) between AFK breaks
AFK_DURATION_MIN = 5 * 60   # Min duration (seconds) of an AFK break
AFK_DURATION_MAX = 15 * 60  # Max duration (seconds) of an AFK break

# Initialize the servo
servo = AngularServo(18, min_angle=0, max_angle=180, min_pulse_width=0.00075, max_pulse_width=0.0025)

def move_servo():
    """Simulate pressing and releasing the key using the servo."""
    print("Pressing key ")
    servo.angle = 70  # Move servo down (press the key)
    time.sleep(0.5)     # Pause for 1 second to simulate holding the key

    print("Releasing key ")
    servo.angle = 0   # Move servo back up (release the key)
    time.sleep(0.5)     # Pause to stabilize

def main():
    # Initialize PyAudio
    audio = pyaudio.PyAudio()

    # Open the microphone stream
    stream = audio.open(format=pyaudio.paInt16,  # 16-bit audio format
                        channels=1,              # Mono audio
                        rate=RATE,               # Sample rate
                        input=True,              # Input stream
                        frames_per_buffer=CHUNK) # Buffer size

    print("Starting the automatic fishing script...")

    # Wait for 2 seconds to ignore initial noise (e.g., game startup sounds)
    time.sleep(2)

    # Start fishing: cast the line
    move_servo()

    # Wait 2 seconds after casting to ignore the cast sound
    last_action_time = time.time()  # Timestamp of last action
    last_trigger_time = 0  # Timestamp of the last trigger
    last_valid_sound_time = time.time()  # Timestamp of the last valid sound trigger
    next_afk_time = time.time() + random.uniform(AFK_INTERVAL_MIN, AFK_INTERVAL_MAX)
    
    while True:
        # Check if it's time for an AFK break
        current_time = time.time()
        if current_time >= next_afk_time:
            afk_duration = random.uniform(AFK_DURATION_MIN, AFK_DURATION_MAX)
            print(f"Taking an AFK break for {afk_duration / 60:.1f} minutes...")
            time.sleep(afk_duration)
            print("Resuming fishing, recasting the line...")
            move_servo()
            last_action_time = time.time()
            last_trigger_time = 0
            last_valid_sound_time = time.time()
            next_afk_time = time.time() + random.uniform(AFK_INTERVAL_MIN, AFK_INTERVAL_MAX)
            print(f"Next AFK break in {(next_afk_time - time.time()) / 60:.1f} minutes")
            continue

        # Read audio data
        data = stream.read(CHUNK, exception_on_overflow=False)
        
        # Convert data to numpy array
        audio_data = np.frombuffer(data, dtype=np.int16)
        
        # Skip if audio data is empty
        if len(audio_data) == 0:
            continue

        # Find the peak amplitude
        peak_amplitude = np.max(np.abs(audio_data))

        # Debugging: Print peak amplitude (optional)
        #print(f"Peak Amplitude: {peak_amplitude}")
        
        # Ignore sound for 2 seconds after casting or reeling in (cooldown)
        current_time = time.time()
        if current_time - last_action_time < COOLDOWN_IGNORE_SECONDS:
            continue  # Skip processing if in cooldown period
        
        # Trigger servo if sound threshold is met and cooldown has passed
        if peak_amplitude > THRESHOLD and (current_time - last_trigger_time > COOLDOWN_SECONDS):
            reel_delay = random.uniform(REEL_DELAY_MIN, REEL_DELAY_MAX)
            print(f"Sound detected, waiting {reel_delay:.1f}s before reeling in...")
            time.sleep(reel_delay)
            move_servo()  # Move the servo (reel in fish)
            last_trigger_time = time.time()  # Update cooldown timer
            last_valid_sound_time = time.time()  # Update the last valid sound time

            # After catching, re-cast the line with a random delay
            cast_delay = random.uniform(CAST_DELAY_MIN, CAST_DELAY_MAX)
            print(f"Waiting {cast_delay:.1f}s before recasting the line...")
            time.sleep(cast_delay)
            print("Recasting the line...")
            move_servo()
            last_action_time = time.time()  # Update last action time to ignore sound

        # If 30 seconds have passed without a valid sound, reset the fishing process
        if current_time - last_valid_sound_time > TIMEOUT_SECONDS:
            print("No valid sound detected in the last 30 seconds. Restarting fishing...")
            # Start over by casting the line again
            move_servo()
            last_action_time = time.time()  # Reset action time to ignore sound after recasting
            last_trigger_time = 0  # Reset trigger timer
            last_valid_sound_time = current_time  # Reset valid sound time to now

if __name__ == "__main__":
    main()
