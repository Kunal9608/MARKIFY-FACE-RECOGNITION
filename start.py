import subprocess
import sys

def main():
    processes = []

    try:
        # Start main.py
        processes.append(
            subprocess.Popen([sys.executable, "main.py"])
        )

        # Start app.py
        processes.append(
            subprocess.Popen([sys.executable, "app.py"])
        )

        print("main.py and app.py are running...")

        # Wait for both processes
        for process in processes:
            process.wait()

    except KeyboardInterrupt:
        print("\nStopping both processes...")

        for process in processes:
            process.terminate()

        for process in processes:
            process.wait()

if __name__ == "__main__":
    main()
