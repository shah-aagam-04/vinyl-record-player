import json
import os
import sys

# Allow running as `python3 install/setup.py` from the repo root.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mfrc522 import SimpleMFRC522

from config import MUSIC_DIR, RFID_FILE


def read_rfid_file():
    rfid_map = {}
    try:
        with open(RFID_FILE, "r") as file:
            rfid_map = json.load(file)
    except FileNotFoundError:
        print("Info: no rfid.json yet, a new one will be created.")
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON: {e}")
    return rfid_map


def write_rfid_file(rfid_map):
    with open(RFID_FILE, "w") as json_file:
        json.dump(rfid_map, json_file, indent=4)


def list_albums():
    """Return immediate subfolders of the music library (each = one album/playlist)."""
    if not os.path.isdir(MUSIC_DIR):
        print(f"Music directory {MUSIC_DIR} does not exist.")
        return []
    return sorted(
        name
        for name in os.listdir(MUSIC_DIR)
        if not name.startswith(".") and os.path.isdir(os.path.join(MUSIC_DIR, name))
    )


def choose_music():
    """Prompt the user to pick an album folder (or type a relative path)."""
    albums = list_albums()
    if albums:
        print(f"\nAvailable albums in {MUSIC_DIR}:")
        for i, album in enumerate(albums, 1):
            print(f"  {i}. {album}")
        print("Enter a number, or type a path relative to the music directory.")
    else:
        print(f"\nNo album folders found in {MUSIC_DIR}.")
        print("Type a path relative to the music directory (or add music first).")

    choice = input("Selection: ").strip()
    if not choice:
        return None

    if choice.isdigit() and albums and 1 <= int(choice) <= len(albums):
        return albums[int(choice) - 1]

    if os.path.exists(os.path.join(MUSIC_DIR, choice)):
        return choice

    print(f"'{choice}' was not found in {MUSIC_DIR}.")
    return None


def _prompt_continue(action_label):
    print("\nPlease choose an option:")
    print(f"1. {action_label}")
    print("2. Exit")
    return input("Enter your choice: ").strip() != "2"


def write_rfid_tags():
    rfid = SimpleMFRC522()
    rfid_map = read_rfid_file()

    while True:
        print("\nPlease scan an RFID tag:")
        rfid_id = str(rfid.read_id())
        print(f"RFID ID {rfid_id} detected.")

        music_path = choose_music()
        if music_path:
            rfid_map[rfid_id] = music_path
            write_rfid_file(rfid_map)
            print(f"Mapped RFID {rfid_id} -> {music_path}")

        if not _prompt_continue("Write another RFID tag"):
            break


def read_rfid_tags():
    rfid = SimpleMFRC522()
    rfid_map = read_rfid_file()

    while True:
        print("\nPlease scan an RFID tag:")
        rfid_id = str(rfid.read_id())

        if rfid_id in rfid_map:
            print(f"RFID ID {rfid_id} is mapped to '{rfid_map[rfid_id]}'.")
        else:
            print(f"RFID ID {rfid_id} is not configured.")

        if not _prompt_continue("Read another RFID tag"):
            break


def show_library():
    albums = list_albums()
    if not albums:
        print(f"No album folders found in {MUSIC_DIR}.")
        return
    print(f"\nAlbums in {MUSIC_DIR}:")
    for album in albums:
        print(f"  - {album}")


def get_user_choice():
    actions = {
        "1": ("Write RFID tags", write_rfid_tags),
        "2": ("Read RFID tags", read_rfid_tags),
        "3": ("List music library", show_library),
    }

    exit_key = str(len(actions) + 1)

    while True:
        print("\nPlease choose an option:")
        for key, (label, _) in actions.items():
            print(f"{key}. {label}")
        print(f"{exit_key}. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == exit_key:
            print("Exiting the program.")
            break

        action = actions.get(choice)
        if not action:
            print("Invalid choice. Please try again.")
            continue

        label, func = action
        print(f"You selected: {label}")
        func()


if __name__ == "__main__":
    get_user_choice()
