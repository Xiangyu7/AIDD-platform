import subprocess
import time
import os
import socket

def check_port(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def kill_port(port):
    try:
        result = subprocess.run(
            f'netstat -ano | findstr ":{port}" | findstr "LISTENING"',
            shell=True, capture_output=True, text=True
        )
        if result.stdout:
            for line in result.stdout.split('\n'):
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 5:
                        pid = parts[-1]
                        try:
                            subprocess.run(f'taskkill /F /PID {pid}', 
                                        shell=True, capture_output=True)
                            print(f"  Killed process {pid} on port {port}")
                        except:
                            pass
    except:
        pass

def main():
    python_exe = r"C:\ProgramData\anaconda3\envs\aidd-new\python.exe"
    project_dir = r"C:\Users\Administrator\Desktop\AIDD_Workspace\AIDD-advanced"
    
    print("=" * 60)
    print("AIDD Platform - Starting Services")
    print("=" * 60)
    
    print("\n[1/4] Checking Python...")
    if not os.path.exists(python_exe):
        print("ERROR: Python not found!")
        return
    print(f"OK: {python_exe}")
    
    print("\n[2/4] Checking dependencies...")
    try:
        subprocess.run([python_exe, "-c", "import fastapi"], 
                      capture_output=True, check=True)
        print("OK: Dependencies ready")
    except:
        print("Installing FastAPI...")
        subprocess.run([python_exe, "-m", "pip", "install", 
                      "fastapi", "uvicorn", "pydantic", "python-multipart", "-q"])
        print("OK: Dependencies installed")
    
    print("\n[3/4] Cleaning ports...")
    ports = [8001, 8002, 8003, 8004]
    for port in ports:
        if check_port(port):
            print(f"  Port {port} in use, killing...")
            kill_port(port)
    time.sleep(2)
    
    print("\n[4/4] Starting services...")
    print("")
    
    services = [
        ("service_preprocess.py", 8001, "Preprocess"),
        ("service_inference.py", 8002, "Inference"),
        ("service_generation.py", 8003, "Generation"),
        ("service_orchestration.py", 8004, "Orchestration"),
    ]
    
    for filename, port, name in services:
        script_path = os.path.join(project_dir, "services", filename)
        print(f"  Starting {name} Service (port {port})...")
        
        cmd = f'start "AIDD-{name}" cmd /k "cd /d {project_dir} && {python_exe} services\\{filename}"'
        subprocess.Popen(cmd, shell=True, creationflags=subprocess.CREATE_NEW_CONSOLE)
        time.sleep(2)
    
    print("")
    print("=" * 60)
    print("All services started!")
    print("=" * 60)
    print("")
    print("Service URLs:")
    print("  - Preprocess:    http://localhost:8001")
    print("  - Inference:     http://localhost:8002")
    print("  - Generation:    http://localhost:8003")
    print("  - Orchestration: http://localhost:8004")
    print("")
    print("API Docs:")
    print("  - http://localhost:8001/docs")
    print("  - http://localhost:8002/docs")
    print("  - http://localhost:8003/docs")
    print("  - http://localhost:8004/docs")
    print("")
    print("=" * 60)

if __name__ == "__main__":
    main()
