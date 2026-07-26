#!/usr/bin/env python3
"""One-time setup: set staff password, seed content + config. Run on the Pi."""
import os, sys, getpass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib.config as config
import lib.content as content

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

def main():
    password = None
    if "--password" in sys.argv:
        password = sys.argv[sys.argv.index("--password")+1]
    else:
        pw1 = getpass.getpass("Choose a staff password: ")
        pw2 = getpass.getpass("Confirm password: ")
        if pw1 != pw2 or not pw1:
            print("Passwords did not match or were empty."); sys.exit(1)
        password = pw1
    config.set_password(DATA, password)
    content.ensure_files(DATA)
    print("Setup complete.")
    print(f"  Display:  http://localhost:2849/")
    print(f"  Staff:    http://<this-Pi's-IP>:2849/staff  (e.g. http://open-lobby.local:2849/staff)")

if __name__ == "__main__":
    main()