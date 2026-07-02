import json
import sys
import threading
import time

import RPi.GPIO as GPIO
from gpiozero import DigitalInputDevice, DigitalOutputDevice
from gpiozero.pins.lgpio import LGPIOFactory
from mfrc522 import SimpleMFRC522
from mpd import MPDClient
from mpd.base import ConnectionError as MPDConnectionError

from config import HALL_SENSOR_PIN, MPD_HOST, MPD_PORT, RFID_FILE, STEPPER_PINS


class LocalPlayer:
    """Plays music from the local library through MPD, which outputs to the
    I2S DAC. Replaces the Spotify backend: an RFID tag now maps to a local
    album folder or track file instead of a Spotify URI."""

    def __init__(self):
        self.client = MPDClient()
        self.client.timeout = 10
        self.connect()
        self.init_rfid_map()
        self.playback_cache = {}
        self.current_path = None

    def connect(self):
        try:
            self.client.connect(MPD_HOST, MPD_PORT)
            print(f"Connected to MPD at {MPD_HOST}:{MPD_PORT}")
        except Exception as e:
            print(f"Error: unable to connect to MPD ({e}). Is the mpd service running?")
            sys.exit(1)

    def ensure_connection(self):
        """MPD drops idle sockets; ping and reconnect if the link is stale."""
        try:
            self.client.ping()
        except (MPDConnectionError, ConnectionError, OSError):
            try:
                self.client.disconnect()
            except Exception:
                pass
            self.client.connect(MPD_HOST, MPD_PORT)

    def init_rfid_map(self):
        rfid_map = {}
        try:
            with open(RFID_FILE, "r") as file:
                rfid_map = json.load(file)
            if not rfid_map:
                print("Warning: RFID map is empty.")
        except FileNotFoundError:
            print(f"Warning: RFID map file {RFID_FILE} not found.")
        except json.JSONDecodeError as e:
            print(f"Error decoding JSON: {e}")
        self.rfid_map = rfid_map

    def play(self, rfid_id):
        path = self.rfid_map.get(str(rfid_id))
        if not path:
            print(f"No music mapped to RFID {rfid_id}")
            return

        self.ensure_connection()
        resume = path == self.playback_cache.get("path")

        try:
            self.client.clear()
            # add() accepts either a directory (album/playlist) or a single
            # file, relative to MPD's music_directory.
            self.client.add(path)
        except Exception as e:
            print(f"Failed to queue '{path}': {e}")
            return

        try:
            if resume and self.playback_cache.get("elapsed") is not None:
                song = self.playback_cache.get("song", 0)
                elapsed = self.playback_cache.get("elapsed", 0)
                print(f"Resuming '{path}' at track {song} ({elapsed:.0f}s)")
                self.client.play(song)
                self.client.seekcur(elapsed)
            else:
                print(f"Playing '{path}'")
                self.client.play()
        except Exception as e:
            print(f"Failed to start playback: {e}")

        self.current_path = path

    def pause(self):
        self.ensure_connection()
        try:
            self.store_playback()
            self.client.pause(1)
        except Exception as e:
            print(f"Failed to pause playback: {e}")

    def store_playback(self):
        status = self.client.status()
        self.playback_cache = {
            "path": self.current_path,
            "song": int(status.get("song", 0)),
            "elapsed": float(status.get("elapsed", 0.0)),
        }
        print(f"Stored playback: {self.playback_cache}")


class StepperMotor:
    STEP_SEQUENCE = [
        [1, 0, 0, 1],
        [1, 0, 0, 0],
        [1, 1, 0, 0],
        [0, 1, 0, 0],
        [0, 1, 1, 0],
        [0, 0, 1, 0],
        [0, 0, 1, 1],
        [0, 0, 0, 1],
    ]
    STEP_DELAY = 0.002

    def __init__(self):
        self.pins = [DigitalOutputDevice(pin) for pin in STEPPER_PINS]
        self._running = False
        self._thread = None

    def _run(self):
        print("Stepper motor thread started")
        while self._running:
            for step in self.STEP_SEQUENCE:
                for pin, value in zip(self.pins, step):
                    pin.value = value
                time.sleep(self.STEP_DELAY)
        self._stop_pins()
        print("Stepper motor thread stopped")

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def _stop_pins(self):
        for pin in self.pins:
            pin.off()


class RecordPlayer:
    def __init__(self, player, motor, rfid, hall_sensor):
        self.player = player
        self.motor = motor
        self.rfid = rfid
        self.hall_sensor = hall_sensor

        self.current_rfid = None
        self.spinning = False

    def update(self):
        magnet_detected = self.hall_sensor.value

        if magnet_detected and not self.spinning:
            print("Magnet detected → start")
            self.spinning = True
            self.motor.start()

        elif not magnet_detected and self.spinning:
            print("Magnet lost → stop")
            self.spinning = False
            self.current_rfid = None
            self.motor.stop()
            self.player.pause()

        if self.spinning:
            rfid_id = self.rfid.read_id_no_block()
            if rfid_id and rfid_id != self.current_rfid:
                print(f"RFID changed: {rfid_id}")
                self.current_rfid = rfid_id
                self.player.play(rfid_id)


def main():
    print("Starting Record Player")
    player = LocalPlayer()
    motor = StepperMotor()
    rfid = SimpleMFRC522()
    hall_sensor = DigitalInputDevice(HALL_SENSOR_PIN, pull_up=True, pin_factory=LGPIOFactory())

    record_player = RecordPlayer(
        player=player,
        motor=motor,
        rfid=rfid,
        hall_sensor=hall_sensor,
    )

    try:
        while True:
            record_player.update()
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("Shutting down...")
    finally:
        motor.stop()
        GPIO.cleanup()


if __name__ == "__main__":
    main()
