import subprocess
import os
import time
import sys

WORKDIR = r"C:\Users\Administrator\Desktop\AIDD_Workspace\AIDD-advanced"
PYTHON = r"C:\ProgramData\anaconda3\envs\aidd-new\python.exe"
NATAPP_TOKEN = "af87358f88a3c9db"

def run_command(cmd, wait=0):
    subprocess.run(cmd, shell=True)
    if wait > 0:
        time.sleep(wait)

def main():
    print("="*50)
    print("  AIDD Platform 一键启动")
    print("  清理端口 + 启动服务 + 内网穿透")
    print("="*50)
    print()
    
    print("[1/5] 清理旧进程和端口...")
    run_command('taskkill /F /IM python.exe', 1)
    run_command('taskkill /F /IM natapp.exe', 1)
    print("    清理完成!")
    print()
    
    print("[2/5] 启动 natapp 内网穿透...")
    natapp_path = os.path.join(WORKDIR, "natapp.exe")
    subprocess.Popen(
        f'"{natapp_path}" -authtoken={NATAPP_TOKEN}',
        cwd=WORKDIR,
        shell=True,
        stdout=open(os.devnull, 'wb'),
        stderr=open(os.devnull, 'wb')
    )
    print("    natapp 已启动")
    time.sleep(3)
    print()
    
    print("[3/5] 启动后端服务...")
    
    services = [
        ("service_preprocess.py", 8001),
        ("service_inference.py", 8002),
        ("service_generation.py", 8003),
        ("service_orchestration.py", 8004),
    ]
    
    for script, port in services:
        service_path = os.path.join(WORKDIR, "services", script)
        print(f"    启动端口 {port}...")
        subprocess.Popen(
            f'"{PYTHON}" "{service_path}"',
            cwd=WORKDIR,
            shell=True,
            stdout=open(os.devnull, 'wb'),
            stderr=open(os.devnull, 'wb')
        )
        time.sleep(2)
    
    print()
    print("[4/5] 等待服务启动...")
    time.sleep(5)
    
    print()
    print("[5/5] 检查端口状态...")
    print("="*50)
    result = subprocess.run('netstat -ano | findstr "LISTENING" | findstr "800"', shell=True, capture_output=True, text=True)
    print(result.stdout)
    
    print()
    print("="*50)
    print("  启动完成!")
    print("="*50)
    print()
    print("本地访问：")
    print("  API文档: http://localhost:8004/docs")
    print()
    print("外网访问：")
    print("  http://xc3e6c99.natappfree.cc")
    print("  www.novadrag.com")
    print()
    print("按 Ctrl+C 退出...")
    
    while True:
        time.sleep(1)

if __name__ == "__main__":
    main()
