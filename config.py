import os

# --- MPD (Music Player Daemon) connection -----------------------------------
# MPD handles the actual audio decoding/playback and outputs to the I2S DAC.
MPD_HOST = os.getenv("MPD_HOST", "localhost")
MPD_PORT = int(os.getenv("MPD_PORT", "6600"))

# --- Local music library ----------------------------------------------------
# Root of the music library. This MUST match "music_directory" in mpd.conf.
# rfid.json values are paths relative to this directory (an album folder or a
# single track file).
MUSIC_DIR = os.path.expanduser(os.getenv("VINYL_MUSIC_DIR", "~/music"))

# RFID id -> relative music path mapping, stored next to the source files.
RFID_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rfid.json")

# --- GPIO pin assignments (BCM numbering) -----------------------------------
# The I2S DAC (PCM5102) hard-claims GPIO18 (BCLK), GPIO19 (LRCK) and GPIO21
# (DIN), and the RC522 uses SPI0 (GPIO 8/9/10/11 + RST on 25). The stepper is
# therefore moved off the original 18-based pins onto these free GPIOs.
HALL_SENSOR_PIN = 17
STEPPER_PINS = [6, 13, 16, 26]
