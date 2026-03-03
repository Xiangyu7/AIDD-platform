#!/usr/bin/env python3
"""
测试薛定谔Glide对接 - 仅对接步骤
"""
import os
import subprocess
import tempfile

# 设置环境变量
os.environ["SCHRODINGER"] = r"D:\NIUBI666"
os.environ["SCHRODINGER_LICENSE_FILE"] = r"D:\NIUBI666\licenses\25-3.lic"

# 工作目录
WORK_DIR = tempfile.gettempdir()
print(f"工作目录: {WORK_DIR}")

# 测试文件
LIGAND = r"D:\NIUBI666\tutorials\glide_extracted\1fjs_prep_lig.mae.gz"
GRID_FILE = os.path.join(WORK_DIR, "test_grid.zip")

# Glide命令
GLIDE = r"D:\NIUBI666\glide.exe"

def run_cmd(cmd, timeout=600):
    """运行命令"""
    env = os.environ.copy()
    env["SCHRODINGER"] = r"D:\NIUBI666"
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, 
                           shell=True, env=env, cwd=WORK_DIR)
    return result

# 对接
print("\n=== 对接测试 ===")
dock_in = os.path.join(WORK_DIR, "test_dock.inp")

dock_content = f"""JOBNAME test_dock
GRIDFILE {GRID_FILE}
LIGANDFILE {LIGAND}
PRECISION SP
POSES_PER_LIG 10
"""
with open(dock_in, 'w') as f:
    f.write(dock_content)

print(f"Dock输入文件: {dock_in}")
print(f"Grid文件: {GRID_FILE}")
print(f"Ligand文件: {LIGAND}")

cmd = f'"{GLIDE}" "{dock_in}"'
print(f"命令: {cmd}")
print("运行中...")
result = run_cmd(cmd, timeout=600)

print(f"返回码: {result.returncode}")
if result.stdout:
    print(f"stdout: {result.stdout[:1000]}")
if result.stderr:
    print(f"stderr: {result.stderr[:500]}")

# 检查输出文件
print("\n检查输出文件:")
for f in os.listdir(WORK_DIR):
    if 'test_dock' in f.lower():
        filepath = os.path.join(WORK_DIR, f)
        size = os.path.getsize(filepath) if os.path.isfile(filepath) else 0
        print(f"  {f}: {size} bytes")

print("\n测试完成")
