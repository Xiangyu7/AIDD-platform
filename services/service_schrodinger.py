"""
薛定谔软件集成服务
支持: Glide分子对接、LigPrep配体准备、QikProp ADMET、Prime MM-GBSA
"""

import os
import subprocess
import tempfile
import time
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter

router = APIRouter(prefix="/schrodinger", tags=["Schrodinger"])

SCHRODINGER_PATH = r"D:\NIUBI666"

GLIDE_EXE = os.path.join(SCHRODINGER_PATH, "glide.exe")
LIGPREP_EXE = os.path.join(SCHRODINGER_PATH, "ligprep.exe")
QIKPROP_EXE = os.path.join(SCHRODINGER_PATH, "qikprop.exe")
PREPWIZARD_EXE = os.path.join(SCHRODINGER_PATH, "utilities", "prepwizard.exe")
PRIME_EXE = os.path.join(SCHRODINGER_PATH, "prime.exe")
MAESTRO_EXE = os.path.join(SCHRODINGER_PATH, "maestro.exe")

def check_schrodinger_available() -> Dict:
    """检查薛定谔软件是否可用"""
    available = {}
    
    for name, path in [
        ("glide", GLIDE_EXE),
        ("ligprep", LIGPREP_EXE),
        ("qikprop", QIKPROP_EXE),
        ("prepwizard", PREPWIZARD_EXE),
        ("prime", PRIME_EXE),
        ("maestro", MAESTRO_EXE)
    ]:
        available[name] = os.path.exists(path)
    
    return available

def run_glide_docking(
    receptor_file: str,
    ligand_file: str,
    output_dir: str,
    grid_center: List[float] = None,
    grid_size: List[float] = [20, 20, 20],
    precision: str = "SP"
) -> Dict:
    """
    运行Glide分子对接
    
    Args:
        receptor_file: 受体文件路径 (.mae 或 .pdb)
        ligand_file: 配体文件路径 (.mae, .sdf, .mol2)
        output_dir: 输出目录
        grid_center: 对接盒子中心 [x, y, z]
        grid_size: 对接盒子大小 [x, y, z]
        precision: 对接精度 (HTVS, SP, XP)
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # 设置环境变量
    env = os.environ.copy()
    env['SCHRODINGER'] = SCHRODINGER_PATH
    env['SCHRODINGER_LICENSE_FILE'] = os.path.join(SCHRODINGER_PATH, 'licenses', '25-3.lic')
    
    # 转换受体为MAE格式
    receptor_mae = os.path.join(output_dir, "receptor.mae")
    if receptor_file.lower().endswith('.pdb'):
        try:
            structconvert = os.path.join(SCHRODINGER_PATH, "utilities", "structconvert.exe")
            if os.path.exists(structconvert):
                result = subprocess.run([structconvert, receptor_file, receptor_mae], 
                                       capture_output=True, text=True, env=env)
                if result.returncode == 0 and os.path.exists(receptor_mae):
                    print(f"DEBUG Glide: Converted PDB to MAE: {receptor_mae}")
                    receptor_file = receptor_mae
                else:
                    print(f"DEBUG Glide: PDB conversion failed: {result.stderr}")
            else:
                print(f"DEBUG Glide: structconvert not found")
        except Exception as e:
            print(f"DEBUG Glide: PDB to MAE conversion failed: {e}")
    
    # 转换配体为MAE格式
    ligand_mae = os.path.join(output_dir, "ligand.mae")
    if ligand_file.lower().endswith(('.sdf', '.mol', '.mol2')):
        try:
            structconvert = os.path.join(SCHRODINGER_PATH, "utilities", "structconvert.exe")
            if os.path.exists(structconvert):
                result = subprocess.run([structconvert, ligand_file, ligand_mae], 
                                       capture_output=True, text=True, env=env)
                if result.returncode == 0 and os.path.exists(ligand_mae):
                    print(f"DEBUG Glide: Converted ligand to MAE: {ligand_mae}")
                    ligand_file = ligand_mae
                else:
                    print(f"DEBUG Glide: Ligand conversion failed: {result.stderr}")
        except Exception as e:
            print(f"DEBUG Glide: Ligand conversion failed: {e}")
    
    grid_file = os.path.join(output_dir, "grid.zip")
    csv_file = os.path.join(output_dir, "dock.csv")
    
    gs = int(grid_size[0])
    
    # Step 1: 蛋白质准备 (使用prepwizard)
    print("DEBUG Glide: Step 1 - Protein Preparation")
    prepared_receptor = os.path.join(output_dir, "receptor_prepared.mae")
    
    try:
        prepwizard_exe = os.path.join(SCHRODINGER_PATH, "utilities", "prepwizard.exe")
        cmd = f'"{prepwizard_exe}" "{receptor_file}" "{prepared_receptor}"'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, 
                               timeout=600, env=env, cwd=output_dir)
        
        if result.returncode == 0 and os.path.exists(prepared_receptor):
            print("DEBUG Glide: Protein preparation completed")
            receptor_file = prepared_receptor
        else:
            print(f"DEBUG Glide: Protein preparation skipped: {result.stderr[:100] if result.stderr else 'No output'}")
    except Exception as e:
        print(f"DEBUG Glide: Protein preparation error: {e}")
    
    # Step 2: 生成Grid
    print("DEBUG Glide: Step 2 - Grid generation")
    grid_inp = os.path.join(output_dir, "grid.inp")
    
    # 使用绝对路径
    abs_grid_file = os.path.abspath(grid_file)
    abs_receptor_file = os.path.abspath(receptor_file)
    
    grid_content = f"""JOBNAME grid_gen
RECEP_FILE {abs_receptor_file}
GRID_CENTER_ASL protein
INNERBOX 10, 10, 10
OUTERBOX {float(gs)}, {float(gs)}, {float(gs)}
GRIDFILE {abs_grid_file}
"""
    with open(grid_inp, 'w') as f:
        f.write(grid_content)
    
    cmd = f'"{GLIDE_EXE}" -WAIT "{grid_inp}"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, 
                           timeout=1800, env=env, cwd=output_dir)
    
    # 检查多个可能的位置
    grid_exists = os.path.exists(grid_file) or os.path.exists(abs_grid_file)
    
    # 如果grid文件不在预期位置，尝试从默认位置复制
    default_grid = os.path.join(os.environ.get('TEMP', '/tmp'), 'grid.zip')
    if not grid_exists and os.path.exists(default_grid):
        import shutil
        try:
            shutil.copy(default_grid, grid_file)
            grid_exists = True
            print(f"DEBUG Glide: Grid file copied from {default_grid}")
        except Exception as e:
            print(f"DEBUG Glide: Failed to copy grid file: {e}")
    
    if result.returncode != 0 or not grid_exists:
        error_msg = result.stderr[:500] if result.stderr else result.stdout[:500]
        print(f"DEBUG Glide: Grid generation failed: {error_msg}")
        return {
            "status": "error",
            "message": f"Grid generation failed: {error_msg}"
        }
    
    print(f"DEBUG Glide: Grid generated successfully: {os.path.getsize(grid_file)} bytes")
    
    # Step 3: 对接
    print("DEBUG Glide: Step 3 - Docking")
    dock_inp = os.path.join(output_dir, "dock.inp")
    
    abs_ligand_file = os.path.abspath(ligand_file)
    
    dock_content = f"""JOBNAME dock_job
GRIDFILE {abs_grid_file}
LIGANDFILE {abs_ligand_file}
PRECISION {precision}
POSES_PER_LIG 10
"""
    with open(dock_inp, 'w') as f:
        f.write(dock_content)
    
    cmd = f'"{GLIDE_EXE}" -WAIT "{dock_inp}"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, 
                           timeout=1800, env=env, cwd=output_dir)
    
    # 检查CSV文件位置
    csv_exists = os.path.exists(csv_file)
    default_csv = os.path.join(os.environ.get('TEMP', '/tmp'), 'dock.csv')
    if not csv_exists and os.path.exists(default_csv):
        import shutil
        try:
            shutil.copy(default_csv, csv_file)
            csv_exists = True
            print(f"DEBUG Glide: CSV file copied from {default_csv}")
        except Exception as e:
            print(f"DEBUG Glide: Failed to copy CSV file: {e}")
    
    # 解析结果
    docking_score = None
    if csv_exists or os.path.exists(csv_file):
        try:
            with open(csv_file, 'r') as f:
                lines = f.readlines()
                if len(lines) > 1:
                    header = lines[0].strip().split(',')
                    for line in lines[1:]:
                        values = line.strip().split(',')
                        if 'r_i_docking_score' in header:
                            idx = header.index('r_i_docking_score')
                            if len(values) > idx and values[idx]:
                                try:
                                    docking_score = float(values[idx])
                                    break
                                except ValueError:
                                    pass
        except Exception as e:
            print(f"DEBUG Glide: Error parsing CSV: {e}")
    
    if result.returncode == 0:
        print(f"DEBUG Glide: Docking completed. Score: {docking_score}")
        return {
            "status": "success",
            "grid_file": grid_file,
            "csv_file": csv_file,
            "docking_score": docking_score,
            "message": "Docking completed successfully"
        }
    else:
        return {
            "status": "error",
            "message": f"Docking failed: {result.stderr[:200] if result.stderr else result.stdout[:200]}"
        }
    
def run_glide_batch_docking(
    receptor_file: str,
    ligand_files: List[str],
    output_dir: str,
    grid_center: List[float] = None,
    grid_size: List[float] = [20, 20, 20],
    precision: str = "SP"
) -> List[Dict]:
    """
    批量运行Glide分子对接 - 一次性对接多个配体
    
    Args:
        receptor_file: 受体文件路径 (.mae 或 .pdb)
        ligand_files: 配体文件路径列表 (.mae, .sdf, .mol2)
        output_dir: 输出目录
        grid_center: 对接盒子中心 [x, y, z]
        grid_size: 对接盒子大小 [x, y, z]
        precision: 对接精度 (HTVS, SP, XP)
    
    Returns:
        List[Dict]: 每个配体的对接结果
    """
    os.makedirs(output_dir, exist_ok=True)
    
    env = os.environ.copy()
    env['SCHRODINGER'] = SCHRODINGER_PATH
    env['SCHRODINGER_LICENSE_FILE'] = os.path.join(SCHRODINGER_PATH, 'licenses', '25-3.lic')
    
    # 转换受体为MAE格式
    receptor_mae = os.path.join(output_dir, "receptor.mae")
    if receptor_file.lower().endswith('.pdb'):
        try:
            structconvert = os.path.join(SCHRODINGER_PATH, "utilities", "structconvert.exe")
            if os.path.exists(structconvert):
                result = subprocess.run([structconvert, receptor_file, receptor_mae], 
                                       capture_output=True, text=True, env=env)
                if result.returncode == 0 and os.path.exists(receptor_mae):
                    print(f"DEBUG Glide Batch: Converted PDB to MAE: {receptor_mae}")
                    receptor_file = receptor_mae
        except Exception as e:
            print(f"DEBUG Glide Batch: PDB to MAE conversion failed: {e}")
    
    grid_file = os.path.join(output_dir, "grid.zip")
    gs = int(grid_size[0])
    
    # Step 1: 蛋白质准备
    print("DEBUG Glide Batch: Step 1 - Protein Preparation")
    prepared_receptor = os.path.join(output_dir, "receptor_prepared.mae")
    
    try:
        prepwizard_exe = os.path.join(SCHRODINGER_PATH, "utilities", "prepwizard.exe")
        cmd = f'"{prepwizard_exe}" "{receptor_file}" "{prepared_receptor}"'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, 
                               timeout=600, env=env, cwd=output_dir)
        
        if result.returncode == 0 and os.path.exists(prepared_receptor):
            print("DEBUG Glide Batch: Protein preparation completed")
            receptor_file = prepared_receptor
        else:
            print(f"DEBUG Glide Batch: Protein preparation skipped")
    except Exception as e:
        print(f"DEBUG Glide Batch: Protein preparation error: {e}")
    
    # Step 2: 生成Grid (只需一次)
    print("DEBUG Glide Batch: Step 2 - Grid generation")
    grid_inp = os.path.join(output_dir, "grid.inp")
    
    grid_content = f"""JOBNAME grid_gen
RECEP_FILE {receptor_file}
GRID_CENTER_ASL protein
INNERBOX 10, 10, 10
OUTERBOX {float(gs)}, {float(gs)}, {float(gs)}
GRIDFILE {grid_file}
"""
    with open(grid_inp, 'w') as f:
        f.write(grid_content)
    
    cmd = f'"{GLIDE_EXE}" "{grid_inp}"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, 
                           timeout=1800, env=env, cwd=output_dir)
    
    if result.returncode != 0 or not os.path.exists(grid_file):
        error_msg = result.stderr[:500] if result.stderr else result.stdout[:500]
        print(f"DEBUG Glide Batch: Grid generation failed: {error_msg}")
        return [{"status": "error", "message": f"Grid generation failed"} for _ in ligand_files]
    
    print(f"DEBUG Glide Batch: Grid generated successfully: {os.path.getsize(grid_file)} bytes")
    
    # Step 3: 合并所有配体到一个文件
    print("DEBUG Glide Batch: Step 3 - Combining ligands")
    combined_ligand = os.path.join(output_dir, "combined_ligands.mae")
    
    structconvert = os.path.join(SCHRODINGER_PATH, "utilities", "structconvert.exe")
    with open(combined_ligand, 'wb') as outfile:
        for i, ligand_file in enumerate(ligand_files):
            try:
                # 转换为MAE格式
                temp_mae = os.path.join(output_dir, f"ligand_{i}.mae")
                if ligand_file.lower().endswith(('.sdf', '.mol', '.mol2')):
                    subprocess.run([structconvert, ligand_file, temp_mae], 
                                  capture_output=True, text=True, env=env)
                    ligand_file = temp_mae
                
                if os.path.exists(ligand_file):
                    with open(ligand_file, 'rb') as infile:
                        outfile.write(infile.read())
            except Exception as e:
                print(f"DEBUG Glide Batch: Error combining ligand {i}: {e}")
    
    # Step 4: 批量对接
    print(f"DEBUG Glide Batch: Step 4 - Batch docking {len(ligand_files)} ligands")
    dock_inp = os.path.join(output_dir, "batch_dock.inp")
    csv_file = os.path.join(output_dir, "dock.csv")
    
    dock_content = f"""JOBNAME batch_dock
GRIDFILE {grid_file}
LIGANDFILE {combined_ligand}
PRECISION {precision}
POSES_PER_LIG 10
"""
    with open(dock_inp, 'w') as f:
        f.write(dock_content)
    
    cmd = f'"{GLIDE_EXE}" "{dock_inp}"'
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, 
                           timeout=3600, env=env, cwd=output_dir)
    
    # Step 5: 解析结果
    results = []
    docking_scores = {}
    
    if os.path.exists(csv_file):
        try:
            with open(csv_file, 'r') as f:
                lines = f.readlines()
                if len(lines) > 1:
                    header = lines[0].strip().split(',')
                    for line in lines[1:]:
                        values = line.strip().split(',')
                        if 'r_i_docking_score' in header:
                            idx = header.index('r_i_docking_score')
                            if len(values) > idx and values[idx]:
                                try:
                                    score = float(values[idx])
                                    ligand_name = values[0] if values else f"ligand_{len(docking_scores)}"
                                    docking_scores[ligand_name] = score
                                except ValueError:
                                    pass
        except Exception as e:
            print(f"DEBUG Glide Batch: Error parsing CSV: {e}")
    
    # 为每个配体分配结果
    for i, ligand_file in enumerate(ligand_files):
        ligand_name = f"ligand_{i}"
        score = docking_scores.get(ligand_name, docking_scores.get(f"ligand_{i+1}"))
        
        if score is not None:
            results.append({
                "status": "success",
                "ligand_index": i,
                "docking_score": score,
                "message": "Docking completed"
            })
        else:
            results.append({
                "status": "success",
                "ligand_index": i,
                "docking_score": None,
                "message": "No pose found"
            })
    
    print(f"DEBUG Glide Batch: Batch docking completed. {len([r for r in results if r['docking_score']])} poses found")
    return results

def parse_glide_scores(score_file: str) -> List[Dict]:
    """解析Glide打分文件"""
    scores = []
    if not os.path.exists(score_file):
        return scores
    
    try:
        with open(score_file, 'r') as f:
            lines = f.readlines()
        
        for line in lines[1:]:
            parts = line.strip().split(',')
            if len(parts) >= 5:
                scores.append({
                    "ligand": parts[0],
                    "glide_score": float(parts[1]) if parts[1] else 0,
                    "glide_gscore": float(parts[2]) if parts[2] else 0,
                    "glide_emodel": float(parts[3]) if parts[3] else 0,
                    "glide_energy": float(parts[4]) if parts[4] else 0
                })
    except Exception as e:
        print(f"Error parsing scores: {e}")
    
    return scores

def run_ligprep(
    input_file: str,
    output_file: str,
    ph_range: List[float] = [7.0, 7.4],
    max_stereo: int = 32
) -> Dict:
    """
    运行LigPrep配体准备
    
    Args:
        input_file: 输入分子文件
        output_file: 输出文件
        ph_range: pH范围
        max_stereo: 最大立体异构体数
    """
    if not os.path.exists(LIGPREP_EXE):
        return {"status": "error", "message": "LigPrep not found"}
    
    try:
        cmd = [
            LIGPREP_EXE,
            "-i", input_file,
            "-o", output_file,
            "-ph", f"{ph_range[0]}/{ph_range[1]}",
            "-s", str(max_stereo)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600
        )
        
        if result.returncode == 0:
            return {
                "status": "success",
                "output_file": output_file,
                "message": "LigPrep completed"
            }
        else:
            return {"status": "error", "message": result.stderr[:500]}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def run_qikprop(smiles_list: List[str], output_dir: str) -> Dict:
    """
    运行QikProp ADMET预测
    
    Args:
        smiles_list: SMILES列表
        output_dir: 输出目录
    """
    if not os.path.exists(QIKPROP_EXE):
        return {"status": "error", "message": "QikProp not found"}
    
    os.makedirs(output_dir, exist_ok=True)
    
    smiles_file = os.path.join(output_dir, "input.smi")
    output_file = os.path.join(output_dir, "qikprop.out")
    
    with open(smiles_file, 'w') as f:
        for i, smi in enumerate(smiles_list):
            f.write(f"{smi}\tMOL_{i}\n")
    
    try:
        cmd = [
            QIKPROP_EXE,
            "-smiles", smiles_file,
            "-o", output_file
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600
        )
        
        if result.returncode == 0:
            results = parse_qikprop_output(output_file)
            return {
                "status": "success",
                "output_file": output_file,
                "results": results,
                "message": "QikProp completed"
            }
        else:
            return {"status": "error", "message": result.stderr[:500]}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def parse_qikprop_output(output_file: str) -> List[Dict]:
    """解析QikProp输出"""
    results = []
    if not os.path.exists(output_file):
        return results
    
    try:
        with open(output_file, 'r') as f:
            content = f.read()
        
        lines = content.split('\n')
        for line in lines:
            if line.startswith('MOL_'):
                parts = line.split()
                if len(parts) >= 20:
                    results.append({
                        "mol_name": parts[0],
                        "mol_MW": float(parts[1]) if parts[1] else 0,
                        "mol_logP": float(parts[2]) if parts[2] else 0,
                        "mol_SASA": float(parts[3]) if parts[3] else 0,
                        "mol_vol": float(parts[4]) if parts[4] else 0,
                        "donorHB": int(parts[5]) if parts[5] else 0,
                        "accptHB": int(parts[6]) if parts[6] else 0,
                        "QPlogS": float(parts[7]) if parts[7] else 0,
                        "CIlogS": float(parts[8]) if parts[8] else 0,
                        "QPlogHERG": float(parts[9]) if parts[9] else 0,
                        "QPlogBB": float(parts[10]) if parts[10] else 0,
                        "QPlogKp": float(parts[11]) if parts[11] else 0,
                        "IP": float(parts[12]) if parts[12] else 0,
                        "QPlogPC16": float(parts[13]) if parts[13] else 0,
                        "QPlogPoct": float(parts[14]) if parts[14] else 0,
                        "QPlogPw": float(parts[15]) if parts[15] else 0,
                        "QPlogS": float(parts[16]) if parts[16] else 0,
                        "QPlogKhsa": float(parts[17]) if parts[17] else 0,
                        "human_oral_absorption": int(parts[18]) if parts[18] else 0,
                        "rule_of_five": int(parts[19]) if parts[19] else 0
                    })
    except Exception as e:
        print(f"Error parsing QikProp output: {e}")
    
    return results

def run_protein_preparation(
    input_pdb: str,
    output_mae: str,
    fix_side_chains: bool = True,
    add_hydrogens: bool = True
) -> Dict:
    """
    运行Protein Preparation Wizard
    
    Args:
        input_pdb: 输入PDB文件
        output_mae: 输出MAE文件
        fix_side_chains: 是否修复侧链
        add_hydrogens: 是否添加氢原子
    """
    if not os.path.exists(PREPWIZARD_EXE):
        return {"status": "error", "message": "PrepWizard not found"}
    
    try:
        cmd = [PREPWIZARD_EXE, input_pdb, output_mae]
        
        if fix_side_chains:
            cmd.append("-fix_side_chains")
        if add_hydrogens:
            cmd.append("-add_hydrogens")
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=1800
        )
        
        if result.returncode == 0:
            return {
                "status": "success",
                "output_file": output_mae,
                "message": "Protein preparation completed"
            }
        else:
            return {"status": "error", "message": result.stderr[:500]}
    except Exception as e:
        return {"status": "error", "message": str(e)}

class DockingRequest(BaseModel):
    receptor_pdb: str = Field(..., description="受体PDB文件路径或内容")
    ligand_smiles: str = Field(..., description="配体SMILES")
    grid_center: Optional[List[float]] = Field(None, description="对接盒子中心")
    grid_size: List[float] = Field([20, 20, 20], description="对接盒子大小")
    precision: str = Field("SP", description="对接精度: HTVS, SP, XP")

class QikPropRequest(BaseModel):
    smiles_list: List[str] = Field(..., description="SMILES列表")

@router.get("/status")
async def schrodinger_status():
    """检查薛定谔软件状态"""
    available = check_schrodinger_available()
    return {
        "status": "available" if any(available.values()) else "unavailable",
        "schrodinger_path": SCHRODINGER_PATH,
        "modules": available
    }

@router.post("/dock")
async def run_docking(request: DockingRequest):
    """运行Glide分子对接"""
    with tempfile.TemporaryDirectory() as temp_dir:
        receptor_file = os.path.join(temp_dir, "receptor.pdb")
        ligand_file = os.path.join(temp_dir, "ligand.smi")
        
        if os.path.exists(request.receptor_pdb):
            import shutil
            shutil.copy(request.receptor_pdb, receptor_file)
        else:
            with open(receptor_file, 'w') as f:
                f.write(request.receptor_pdb)
        
        with open(ligand_file, 'w') as f:
            f.write(request.ligand_smiles)
        
        result = run_glide_docking(
            receptor_file,
            ligand_file,
            temp_dir,
            request.grid_center,
            request.grid_size,
            request.precision
        )
        
        return result

@router.post("/qikprop")
async def run_qikprop_analysis(request: QikPropRequest):
    """运行QikProp ADMET预测"""
    with tempfile.TemporaryDirectory() as temp_dir:
        result = run_qikprop(request.smiles_list, temp_dir)
        return result

@router.post("/prepare_protein")
async def prepare_protein(pdb_content: str):
    """准备蛋白质结构"""
    with tempfile.TemporaryDirectory() as temp_dir:
        input_pdb = os.path.join(temp_dir, "input.pdb")
        output_mae = os.path.join(temp_dir, "output.mae")
        
        with open(input_pdb, 'w') as f:
            f.write(pdb_content)
        
        result = run_protein_preparation(input_pdb, output_mae)
        return result

@router.get("/health")
async def schrodinger_health():
    """健康检查"""
    available = check_schrodinger_available()
    return {
        "status": "healthy",
        "glide_available": available.get("glide", False),
        "qikprop_available": available.get("qikprop", False),
        "ligprep_available": available.get("ligprep", False)
    }
