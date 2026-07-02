# RFID Record Player (Local / I2S DAC edition)

<img src="./docs/images/record_player.png" />

A modern record player that repurposes a record player coaster as an interface for controlling music playback via RFID and a Raspberry Pi, combining the physical experience of vinyl with digital playback.

This is a fork of [fatihak/RFID-Record-Player](https://github.com/fatihak/RFID-Record-Player) modified to:

- **Play music from a local library** (FLAC/MP3/WAV on the Pi) instead of streaming from Spotify.
- **Output audio through a PCM5102 I2S DAC** on the record player itself instead of a Spotify Connect device.

Playback is handled by [MPD (Music Player Daemon)](https://www.musicpd.org/), which decodes local files and outputs them to the I2S DAC. An RFID tag maps to a local album folder (or track) rather than a Spotify URI.

## Components

- Raspberry Pi 3B+ (or Zero 2 W / any Pi with a 40-pin header)
- MicroSD Card
- Vinyl Record Coasters
- 28BYJ-48 ULN2003 5V Stepper Motor & ULN2003 Driver Board
- A3144E Hall Effect Magnetic Sensor Module
- RC522 RFID Reader Module (with headers)
- NTAG213 NFC Tags
- 5x2mm Magnet
- **PCM5102 / PCM5102A I2S DAC board**
- **Amplifier + speakers** (e.g. a PAM8403 board with two small speakers)
- Female to Female Dupont Jumper Wires

## Wiring Diagram

> **Note:** the pin map differs from the upstream project. Because the I2S DAC
> hard-claims GPIO18/19/21, the stepper motor has been moved to GPIO 6/13/16/26.

### PCM5102 I2S DAC

| Pi Pin              | PCM5102 Pin | Notes                          |
|---------------------|-------------|--------------------------------|
| Pin 12 (GPIO 18)    | BCK         | I2S bit clock                  |
| Pin 35 (GPIO 19)    | LRCK        | I2S left/right word clock      |
| Pin 40 (GPIO 21)    | DIN         | I2S data in                    |
| Pin 1 / 17 (3.3V)   | VIN         |                                |
| GND                 | GND         |                                |
| GND                 | SCK         | tie to GND (use Pi's clock)    |
| 3.3V                | XSMT        | tie high to un-mute the output |
| GND                 | FMT         | I2S format                     |

Analog L / R / GND from the PCM5102 output go to your amplifier/speakers.

### ULN2003 Stepper Motor Driver

| Pi Pin            | ULN2003 Pin |
|-------------------|-------------|
| Pin 31 (GPIO 6)   | IN1         |
| Pin 33 (GPIO 13)  | IN2         |
| Pin 36 (GPIO 16)  | IN3         |
| Pin 37 (GPIO 26)  | IN4         |
| Pin 2 (5V)        | VCC         |
| Pin 6 (GND)       | GND         |

Note: it's best not to power the stepper directly from the Pi’s 5 V pin for long
runs — use a good 5 V supply (≥2 A). The motor can get warm after extended use.

### RC522 RFID Reader (SPI)

| Pi Pin            | RC522 Pin |
|-------------------|-----------|
| Pin 24 (GPIO 8)   | SDA       |
| Pin 23 (GPIO 11)  | SCK       |
| Pin 19 (GPIO 10)  | MOSI      |
| Pin 21 (GPIO 9)   | MISO      |
| Pin 22 (GPIO 25)  | RST       |
| Pin 17 (3.3V)     | 3.3V      |
| Pin 25 (GND)      | GND       |

### A3144 Hall Effect Sensor

| Pi Pin            | A3144 Pin |
|-------------------|-----------|
| Pin 11 (GPIO 17)  | OUT       |
| Pin 1 (3.3V)      | VCC       |
| Pin 9 (GND)       | GND       |

## Installation

1. Clone the repository onto the Pi and enter it.

2. Run the installation script. This installs MPD, sets up the Python virtual
   environment, enables SPI, configures the I2S DAC (`hifiberry-dac` overlay),
   and writes an `mpd.conf` pointing at your music library:
   ```bash
   bash install/install.sh
   ```
   Reboot when prompted so the audio/SPI overlay changes take effect.

3. Add music to your library. Copy album **folders** into the music directory
   (default `~/music`), one folder per album/playlist:
   ```
   ~/music/
     Dark Side of the Moon/
       01 Speak to Me.flac
       02 Breathe.flac
       ...
     Rumours/
       ...
   ```
   Then index the library:
   ```bash
   mpc update
   ```

4. Map RFID tags to albums. Activate the virtual environment and run the setup
   script, then choose **Write RFID tags**, scan a tag, and pick the album:
   ```bash
   source venv/bin/activate
   python3 install/setup.py
   ```
   Mappings are stored in `rfid.json` in the repo root (RFID id → album folder).

5. Start the record player:
   ```bash
   source venv/bin/activate
   python3 record_player.py
   ```

## Configuration

Shared settings live in `config.py`:

- `MUSIC_DIR` — the music library root (must match `music_directory` in `mpd.conf`; default `~/music`).
- `MPD_HOST` / `MPD_PORT` — MPD connection (default `localhost:6600`).
- `HALL_SENSOR_PIN`, `STEPPER_PINS` — GPIO assignments.

These can also be overridden with the `VINYL_MUSIC_DIR`, `MPD_HOST`, and
`MPD_PORT` environment variables.

## Troubleshooting audio

- Verify the DAC is detected: `aplay -l` should list a `hifiberry` / `sndrpihifiberry` card. If the card name differs, update the `device` line in `/etc/mpd.conf`.
- Check MPD sees your files: `mpc update && mpc listall`.
- If MPD can't read files in `~/music` (permission denied), make sure the `mpd`
  user can traverse your home directory — the installer runs
  `usermod -aG <your-group> mpd` and `chmod 750 ~` to allow this.
- Test playback directly: `mpc add "Album Name" && mpc play`.

## Credits

Based on [fatihak/RFID-Record-Player](https://github.com/fatihak/RFID-Record-Player) — see the original [YouTube tutorial](https://youtu.be/fBjv4E7mpA4) for the hardware build, wiring, and 3D-printed enclosure walkthrough.
