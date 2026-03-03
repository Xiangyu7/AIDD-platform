# 薛定谔Glide API使用指南

## 概述

本文档总结了在AIDD项目中集成薛定谔(Schrodinger) Glide分子对接API的经验和最佳实践。

---

## 1. 环境配置

### 1.1 安装路径

```python
SCHRODINGER_PATH = r"D:\NIUBI666"  # 薛定谔安装根目录
GLIDE_EXE = os.path.join(SCHRODINGER_PATH, "glide.exe")
```

### 1.2 许可证配置

```python
# 设置环境变量
os.environ['SCHRODINGER'] = SCHRODINGER_PATH
os.environ['SCHRODINGER_LICENSE_FILE'] = os.path.join(SCHRODINGER_PATH, 'licenses', '25-3.lic')
```

### 1.3 作业服务器 (jserver)

薛定谔需要一个作业服务器来管理任务：

```batch
:: 启动jserver
set SCHRODINGER=D:\NIUBI666
set SCHRODINGER_LICENSE_FILE=D:\NIUBI666\licenses\25-3.lic
"D:\NIUBI666\utilities\jserver.exe" -start
```

**重要提示**：jserver必须在调用Glide之前启动，否则会出现"Failed to create jobid"错误。

---

## 2. Glide分子对接流程

### 2.1 完整流程

```
1. 格式转换 (PDB → MAE)
2. 蛋白质准备 (prepwizard)
3. Grid生成 (glide grid)
4. 分子对接 (glide dock)
5. 结果解析 (CSV文件)
```

### 2.2 格式转换

使用`structconvert`工具转换文件格式：

```python
structconvert = os.path.join(SCHRODINGER_PATH, "utilities", "structconvert.exe")

# PDB → MAE
subprocess.run([structconvert, "receptor.pdb", "receptor.mae"], env=env)

# SDF → MAE
subprocess.run([structconvert, "ligand.sdf", "ligand.mae"], env=env)
```

### 2.3 蛋白质准备

使用`prepwizard`进行蛋白质预处理：

```python
prepwizard_exe = os.path.join(SCHRODINGER_PATH, "utilities", "prepwizard.exe")

cmd = f'"{prepwizard_exe}" "{receptor_file}" "{prepared_receptor}"'
result = subprocess.run(
    cmd,
    shell=True,  # 必须使用shell=True
    capture_output=True,
    text=True,
    timeout=600,
    env=env,
    cwd=output_dir
)
```

**注意事项**：
- 必须使用`shell=True`运行
- 必须设置正确的环境变量
- 超时时间建议设置为600秒以上

### 2.4 Grid生成

创建Grid输入文件：

```python
grid_content = f"""JOBNAME grid_gen
RECEP_FILE {receptor_file}
GRID_CENTER_ASL protein
INNERBOX 10, 10, 10
OUTERBOX 20.0, 20.0, 20.0
GRIDFILE {grid_file}
"""

with open("grid.inp", 'w') as f:
    f.write(grid_content)
```

运行Grid生成：

```python
cmd = f'"{GLIDE_EXE}" "{grid_inp}"'
result = subprocess.run(
    cmd,
    shell=True,
    capture_output=True,
    text=True,
    timeout=1800,  # 30分钟超时
    env=env,
    cwd=output_dir
)

# 检查结果
if os.path.exists(grid_file):
    print(f"Grid生成成功: {os.path.getsize(grid_file)} bytes")
```

### 2.5 分子对接

创建对接输入文件：

```python
dock_content = f"""JOBNAME dock_job
GRIDFILE {grid_file}
LIGANDFILE {ligand_file}
PRECISION SP
POSES_PER_LIG 10
"""

with open("dock.inp", 'w') as f:
    f.write(dock_content)
```

运行对接：

```python
cmd = f'"{GLIDE_EXE}" "{dock_inp}"'
result = subprocess.run(
    cmd,
    shell=True,
    capture_output=True,
    text=True,
    timeout=3600,  # 1小时超时
    env=env,
    cwd=output_dir
)
```

### 2.6 结果解析

对接结果保存在CSV文件中：

```python
csv_file = os.path.join(output_dir, "dock.csv")

with open(csv_file, 'r') as f:
    lines = f.readlines()
    header = lines[0].strip().split(',')
    
    for line in lines[1:]:
        values = line.strip().split(',')
        if 'r_i_docking_score' in header:
            idx = header.index('r_i_docking_score')
            docking_score = float(values[idx])
```

---

## 3. 关键经验总结

### 3.1 必须使用shell=True

薛定谔的工具链依赖Perl脚本和jlaunch启动器，必须通过shell执行：

```python
# ✅ 正确
subprocess.run(cmd, shell=True, env=env)

# ❌ 错误 - 会导致"Failed to create jobid"
subprocess.run([glide_exe, grid_inp], env=env)
```

### 3.2 环境变量必须完整

```python
env = os.environ.copy()
env['SCHRODINGER'] = SCHRODINGER_PATH
env['SCHRODINGER_LICENSE_FILE'] = LICENSE_FILE
```

### 3.3 工作目录设置

建议将`cwd`设置为输出目录：

```python
subprocess.run(cmd, shell=True, cwd=output_dir, env=env)
```

### 3.4 超时设置

| 操作 | 建议超时 |
|------|----------|
| 格式转换 | 60秒 |
| 蛋白质准备 | 600秒 |
| Grid生成 | 1800秒 |
| 分子对接 | 3600秒 |

### 3.5 错误处理

```python
def run_glide_command(cmd, env, cwd, timeout):
    result = subprocess.run(
        cmd, shell=True, 
        capture_output=True, text=True,
        timeout=timeout, env=env, cwd=cwd
    )
    
    if result.returncode != 0:
        error_msg = result.stderr if result.stderr else result.stdout
        print(f"错误: {error_msg[:500]}")
        return None
    
    return result
```

---

## 4. 常见问题与解决方案

### 4.1 "Failed to create jobid"

**原因**：jserver未启动

**解决方案**：
```batch
"D:\NIUBI666\utilities\jserver.exe" -start
```

### 4.2 "Process exited with non-zero exit code"

**原因**：环境变量未正确设置

**解决方案**：确保设置了`SCHRODINGER`和`SCHRODINGER_LICENSE_FILE`

### 4.3 Grid生成超时

**原因**：蛋白质过大或盒子设置不当

**解决方案**：
- 增加超时时间
- 减小盒子尺寸
- 使用预处理的蛋白质

### 4.4 对接无结果

**原因**：配体无法在指定位置找到合适构象

**解决方案**：
- 调整Grid中心位置
- 增大盒子尺寸
- 检查配体结构是否合理

---

## 5. 完整代码示例

```python
import os
import subprocess
import tempfile

def run_glide_docking(receptor_pdb, ligand_sdf, output_dir):
    """完整的Glide对接流程"""
    
    # 1. 设置环境
    SCHRODINGER_PATH = r"D:\NIUBI666"
    env = os.environ.copy()
    env['SCHRODINGER'] = SCHRODINGER_PATH
    env['SCHRODINGER_LICENSE_FILE'] = os.path.join(SCHRODINGER_PATH, 'licenses', '25-3.lic')
    
    # 2. 格式转换
    structconvert = os.path.join(SCHRODINGER_PATH, "utilities", "structconvert.exe")
    receptor_mae = os.path.join(output_dir, "receptor.mae")
    ligand_mae = os.path.join(output_dir, "ligand.mae")
    
    subprocess.run([structconvert, receptor_pdb, receptor_mae], env=env)
    subprocess.run([structconvert, ligand_sdf, ligand_mae], env=env)
    
    # 3. 蛋白质准备
    prepwizard = os.path.join(SCHRODINGER_PATH, "utilities", "prepwizard.exe")
    prepared_receptor = os.path.join(output_dir, "receptor_prepared.mae")
    
    cmd = f'"{prepwizard}" "{receptor_mae}" "{prepared_receptor}"'
    subprocess.run(cmd, shell=True, env=env, cwd=output_dir)
    
    # 4. Grid生成
    grid_file = os.path.join(output_dir, "grid.zip")
    grid_inp = os.path.join(output_dir, "grid.inp")
    
    with open(grid_inp, 'w') as f:
        f.write(f"""JOBNAME grid_gen
RECEP_FILE {prepared_receptor}
GRID_CENTER_ASL protein
INNERBOX 10, 10, 10
OUTERBOX 20.0, 20.0, 20.0
GRIDFILE {grid_file}
""")
    
    glide_exe = os.path.join(SCHRODINGER_PATH, "glide.exe")
    cmd = f'"{glide_exe}" "{grid_inp}"'
    subprocess.run(cmd, shell=True, timeout=1800, env=env, cwd=output_dir)
    
    # 5. 对接
    dock_inp = os.path.join(output_dir, "dock.inp")
    csv_file = os.path.join(output_dir, "dock.csv")
    
    with open(dock_inp, 'w') as f:
        f.write(f"""JOBNAME dock_job
GRIDFILE {grid_file}
LIGANDFILE {ligand_mae}
PRECISION SP
POSES_PER_LIG 10
""")
    
    cmd = f'"{glide_exe}" "{dock_inp}"'
    subprocess.run(cmd, shell=True, timeout=3600, env=env, cwd=output_dir)
    
    # 6. 解析结果
    if os.path.exists(csv_file):
        with open(csv_file, 'r') as f:
            lines = f.readlines()
            if len(lines) > 1:
                header = lines[0].strip().split(',')
                values = lines[1].strip().split(',')
                if 'r_i_docking_score' in header:
                    idx = header.index('r_i_docking_score')
                    return float(values[idx])
    
    return None
```

---

## 6. 多进程并行优化

使用Python的`ProcessPoolExecutor`实现并行对接：

```python
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing

def dock_single_ligand(args):
    """单个配体对接任务"""
    receptor, ligand, output_dir = args
    return run_glide_docking(receptor, ligand, output_dir)

def parallel_docking(receptor, ligands, output_dir, max_workers=4):
    """并行对接多个配体"""
    num_workers = min(max_workers, multiprocessing.cpu_count())
    tasks = [(receptor, ligand, f"{output_dir}/task_{i}") 
             for i, ligand in enumerate(ligands)]
    
    results = []
    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        futures = {executor.submit(dock_single_ligand, task): i 
                   for i, task in enumerate(tasks)}
        
        for future in as_completed(futures):
            idx = futures[future]
            try:
                result = future.result()
                results.append((idx, result))
            except Exception as e:
                results.append((idx, None))
    
    return sorted(results, key=lambda x: x[0])
```

---

## 7. 参考资料

- [Schrodinger Glide文档](https://www.schrodinger.com/glide)
- [Schrodinger命令行工具](https://www.schrodinger.com/scripting)
- [Glide输入文件格式](https://www.schrodinger.com/glide-input-format)

---

## 8. 版本信息

- Schrodinger版本: 2024-1 (mmshare-v7.1)
- Python版本: 3.11
- 操作系统: Windows 10/11

---

*文档创建时间: 2026-03-01*
*项目: AIDD-advanced*
