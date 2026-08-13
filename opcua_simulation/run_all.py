import subprocess
import sys
import time
import os
import argparse
import webbrowser
import atexit

# Ensure stdout uses UTF-8 encoding on Windows to prevent UnicodeEncodeError
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def main():
    parser = argparse.ArgumentParser(description="Run OPC UA Simulation & Web SCADA Gateway")
    parser.add_argument("--debug-server", action="store_true", help="Launch OPC UA Server with debugpy listening on port 5678")
    parser.add_argument("--debug-scada", action="store_true", help="Launch SCADA Gateway with debugpy listening on port 5679")
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser automatically")
    args = parser.parse_args()

    base_dir = os.path.dirname(os.path.abspath(__file__))
    server_script = os.path.join(base_dir, "server", "opcua_server.py")
    scada_script = os.path.join(base_dir, "scada_backend", "app.py")

    print("===================================================================")
    print(" [STARTING] OPC UA INDUSTRIAL SIMULATION & SCADA ENVIRONMENT")
    print("===================================================================")
    print(" 1. OPC UA Server Endpoint: opc.tcp://127.0.0.1:4840/freeopcua/server/")
    print(" 2. Web SCADA Dashboard:     http://localhost:8000")
    if args.debug_server:
        print(" 3. [DEBUG] OPC UA Server debugpy: Listening on port 5678 (waiting for VS Code attach...)")
    if args.debug_scada:
        print(" 4. [DEBUG] SCADA Gateway debugpy: Listening on port 5679 (waiting for VS Code attach...)")
    print("===================================================================")

    server_proc = None
    scada_proc = None
    cleaned_up = False

    def cleanup():
        nonlocal cleaned_up
        if cleaned_up:
            return
        cleaned_up = True
        print("\n [!] Terminating background processes...")
        if server_proc and server_proc.poll() is None:
            try:
                server_proc.terminate()
            except Exception:
                pass
        if scada_proc and scada_proc.poll() is None:
            try:
                scada_proc.terminate()
            except Exception:
                pass
        print(" [OK] Cleanup complete. Exited gracefully.")

    atexit.register(cleanup)

    # Prepare OPC UA Server process command
    if args.debug_server:
        server_cmd = [sys.executable, "-m", "debugpy", "--listen", "5678", "--wait-for-client", server_script]
    else:
        server_cmd = [sys.executable, server_script]

    server_proc = subprocess.Popen(
        server_cmd,
        cwd=os.path.join(base_dir, "server")
    )
    print(" [OK] OPC UA Engine Server process launched.")

    time.sleep(2)  # Give OPC UA Server time to initialize sockets

    # Prepare FastAPI Web SCADA Gateway process command
    if args.debug_scada:
        scada_cmd = [sys.executable, "-m", "debugpy", "--listen", "5679", "--wait-for-client", scada_script]
    else:
        scada_cmd = [sys.executable, scada_script]

    
    print(" [OK] Starting Web SCADA Gateway server on http://localhost:8000...")
    scada_proc = subprocess.Popen(
        scada_cmd,
        cwd=os.path.join(base_dir, "scada_backend")
    )

    time.sleep(2)
    if not args.no_browser:
        print(" [WEB] Opening Web SCADA Dashboard in browser...")
        try:
            webbrowser.open("http://localhost:8000")
        except Exception as e:
            print(f" [!] Could not open browser automatically: {e}")

    try:
        # Keep main script alive and monitor both processes
        while True:
            server_status = server_proc.poll()
            scada_status = scada_proc.poll()

            if server_status is not None:
                print(f" [!] OPC UA Server process exited unexpectedly with code {server_status}")
                break
            if scada_status is not None:
                print(f" [!] SCADA Gateway process exited unexpectedly with code {scada_status}")
                break

            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        cleanup()

if __name__ == "__main__":
    main()




