#!/usr/bin/env python3
"""
测试薛定谔Glide对接 - 使用正确格式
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
RECEPTOR = r"D:\NIUBI666\tutorials\glide_extracted\1fjs_prep_recep.mae.gz"
LIGAND = r"D:\NIUBI666\tutorials\glide_extracted\1fjs_prep_lig.mae.gz"

# Glide命令
GLIDE = r"D:\NIUBI666\glide.exe"

def run_cmd(cmd, timeout=600):
    """运行命令"""
    env = os.environ.copy()
    env["SCHRODINGER"] = r"D:\NIUBI666"
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, 
                           shell=True, env=env, cwd=WORK_DIR)
    return result

# Step 1: 生成Grid (使用正确的格式)
print("\n=== Step 1: 生成Grid ===")
grid_in = os.path.join(WORK_DIR, "test_grid.inp")
grid_out = os.path.join(WORK_DIR, "test_grid.zip")

grid_content = f"""JOBNAME test_grid
RECEP_FILE {RECEPTOR}
GRID_CENTER_ASL protein
INNERBOX 10, 10, 10
OUTERBOX 20.0, 20.0, 20.0
GRIDFILE {grid_out}
"""
with open(grid_in, 'w') as f:
    f.write(grid_content)

print(f"Grid输入文件: {grid_in}")
print(f"Grid输出文件: {grid_out}")

cmd = f'"{GLIDE}" "{grid_in}"'
print(f"命令: {cmd}")
result = run_cmd(cmd, timeout=300)

print(f"返回码: {result.returncode}")
if result.stdout:
    print(f"stdout: {result.stdout[:500]}")
if result.stderr:
    print(f"stderr: {result.stderr[:500]}")

if os.path.exists(grid_out):
    print(f"✓ Grid成功: {os.path.getsize(grid_out)} bytes")
else:
    print("✗ Grid失败")

# Step 2: 对接
if os.path.exists(grid_out):
    print("\n=== Step 2: 对接 ===")
    dock_in = os.path.join(WORK_DIR, "test_dock.inp")
    dock_out = os.path.join(WORK_DIR, "test_docked.maegz")
    
    dock_content = f"""JOBNAME test_dock
GRIDFILE {grid_out}
LIGANDFILE {LIGAND}
PRECISION SP
POSES_PER_LIG 10
"""
    with open(dock_in, 'w') as f:
        f.write(dock_content)
    
    print(f"Dock输入文件: {dock_in}")
    
    cmd = f'"{GLIDE}" "{dock_in}"'
    print(f"命令: {cmd}")
    result = run_cmd(cmd, timeout=600)
    
    print(f"返回码: {result.returncode}")
    if result.stdout:
        print(f"stdout: {result.stdout[:500]}")
    if result.stderr:
        print(f"stderr: {result.stderr[:500]}")
    
    if os.path.exists(dock_out):
        print(f"✓ 对接成功: {os.path.getsize(dock_out)} bytes")
    else:
        print("✗ 对接失败")
        # 检查其他可能的输出文件
        for f in os.listdir(WORK_DIR):
            if 'dock' in f.lower():
                print(f"  发现文件: {f}")

print("\n测试完成")
