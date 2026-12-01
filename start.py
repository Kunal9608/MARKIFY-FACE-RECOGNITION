import subprocess
import sys


def main():
    proc = subprocess.Popen([sys.executable, "main.py"])
    try:
        proc.wait()
    except KeyboardInterrupt:
        print("\nStopping Markify...")
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    main()
