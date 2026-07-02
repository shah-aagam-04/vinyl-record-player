#!/bin/bash

set -e

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python3 is not installed. Please install it first."
    exit 1
fi

# --- Paths ------------------------------------------------------------------
MUSIC_DIR="${VINYL_MUSIC_DIR:-$HOME/music}"

# Raspberry Pi OS Bookworm moved config.txt to /boot/firmware/config.txt.
CONFIG_TXT="/boot/firmware/config.txt"
[ -f "$CONFIG_TXT" ] || CONFIG_TXT="/boot/config.txt"

echo "Installing system dependencies"
sudo apt-get update
sudo apt-get install -y swig liblgpio-dev mpd mpc

echo "Creating music library at $MUSIC_DIR"
mkdir -p "$MUSIC_DIR"

echo "Creating python virtual environment"
python3 -m venv venv
source venv/bin/activate

echo "Installing python dependencies"
pip install -r install/requirements.txt -qq

echo "Enabling SPI interface (RC522)"
sudo raspi-config nonint do_spi 0

echo "Configuring I2S DAC (PCM5102 via hifiberry-dac overlay) in $CONFIG_TXT"
# Disable the onboard analog audio so the DAC is the only/primary card.
sudo sed -i 's/^dtparam=audio=on/#dtparam=audio=on/' "$CONFIG_TXT"
# Enable I2S and the hifiberry-dac overlay (PCM5102 is hifiberry-dac compatible).
grep -q "^dtparam=i2s=on" "$CONFIG_TXT" || echo "dtparam=i2s=on" | sudo tee -a "$CONFIG_TXT" >/dev/null
grep -q "^dtoverlay=hifiberry-dac" "$CONFIG_TXT" || echo "dtoverlay=hifiberry-dac" | sudo tee -a "$CONFIG_TXT" >/dev/null

echo "Configuring MPD"
# Give the mpd service user access to the music library in the user's home.
sudo usermod -aG "$(id -gn)" mpd || true
chmod 750 "$HOME"
chmod -R 755 "$MUSIC_DIR"

# Back up any existing mpd.conf once, then write our configuration.
if [ -f /etc/mpd.conf ] && [ ! -f /etc/mpd.conf.orig ]; then
    sudo cp /etc/mpd.conf /etc/mpd.conf.orig
fi

sudo tee /etc/mpd.conf >/dev/null <<EOF
music_directory     "$MUSIC_DIR"
playlist_directory  "/var/lib/mpd/playlists"
db_file             "/var/lib/mpd/tag_cache"
state_file          "/var/lib/mpd/state"
sticker_file        "/var/lib/mpd/sticker.sql"
bind_to_address     "localhost"
port                "6600"
auto_update         "yes"

audio_output {
    type        "alsa"
    name        "PCM5102 I2S DAC"
    device      "hw:CARD=sndrpihifiberry"
    mixer_type  "software"
}
EOF

sudo systemctl enable mpd
sudo systemctl restart mpd || true

echo ""
echo "Setup complete. Copy album folders into: $MUSIC_DIR"
echo "After reboot, run 'mpc update' to index the library."
echo ""

read -p "Would you like to restart your Raspberry Pi now? [Y/N] " userInput
userInput="${userInput,,}"

if [[ "$userInput" == "y" ]]; then
    echo "Rebooting now..."
    sleep 2
    sudo reboot now
elif [[ "$userInput" == "n" ]]; then
    echo "Please restart later with 'sudo reboot now' to apply the audio/SPI changes."
    exit
else
    echo "Unknown input, please restart later with 'sudo reboot now'."
    sleep 1
fi
