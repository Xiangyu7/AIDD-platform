"""
本地AlphaFold3服务 (通过WSL调用)
使用WSL中的AlphaFold3进行蛋白质结构预测
"""

import os
import subprocess
import tempfile
import time
import json
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/alphafold_local", tags=["AlphaFold-Local"])

WSL_DISTRIBUTION = "Ubuntu-22.04"
ALPHAFOLD3_PATH = "/home/bro/alphafold3"
ALPHAFOLD3_SCRIPT = f"{ALPHAFOLD3_PATH}/run_alphafold.py"

def check_wsl_alphafold() -> Dict:
    """检查WSL中的AlphaFold3"""
    try:
        result = subprocess.run(
            ["wsl", "-d", WSL_DISTRIBUTION, "--", "test", "-f", ALPHAFOLD3_SCRIPT],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        script_exists = result.returncode == 0
        
        result = subprocess.run(
            ["wsl", "-d", WSL_DISTRIBUTION, "--", "ls", "-la", ALPHAFOLD3_PATH],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        return {
            "wsl_available": True,
            "alphafold_path": ALPHAFOLD3_PATH,
            "script_exists": script_exists,
            "directory_contents": result.stdout[:500] if result.stdout else ""
        }
    except Exception as e:
        return {
            "wsl_available": False,
            "error": str(e)
        }

def run_alphafold3(
    fasta_content: str,
    output_dir: str,
    model_preset: str = "monomer",
    use_gpu: bool = True
) -> Dict:
    """
    运行AlphaFold3结构预测
    
    Args:
        fasta_content: FASTA格式的蛋白质序列
        output_dir: 输出目录
        model_preset: 模型预设 (monomer, multimer)
        use_gpu: 是否使用GPU
    """
    try:
        wsl_output_dir = f"/tmp/alphafold_output_{int(time.time())}"
        
        subprocess.run(
            ["wsl", "-d", WSL_DISTRIBUTION, "--", "mkdir", "-p", wsl_output_dir],
            capture_output=True,
            timeout=10
        )
        
        fasta_wsl_path = f"{wsl_output_dir}/input.fasta"
        
        result = subprocess.run(
            ["wsl", "-d", WSL_DISTRIBUTION, "--", "bash", "-c", 
             f"echo '{fasta_content}' > {fasta_wsl_path}"],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        cmd = [
            "wsl", "-d", WSL_DISTRIBUTION, "--",
            "python3", ALPHAFOLD3_SCRIPT,
            "--fasta_paths", fasta_wsl_path,
            "--output_dir", wsl_output_dir,
            "--model_preset", model_preset
        ]
        
        if use_gpu:
            cmd.extend(["--use_gpu"])
        
        print(f"Running AlphaFold3: {' '.join(cmd)}")
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=7200
        )
        
        if result.returncode == 0:
            result_files = subprocess.run(
                ["wsl", "-d", WSL_DISTRIBUTION, "--", "ls", "-la", wsl_output_dir],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            pdb_content = ""
            pdb_wsl_path = f"{wsl_output_dir}/ranked_0.pdb"
            
            cat_result = subprocess.run(
                ["wsl", "-d", WSL_DISTRIBUTION, "--", "cat", pdb_wsl_path],
                capture_output=True,
                text=True,
                timeout=30
            )
            pdb_content = cat_result.stdout
            
            confidence = {}
            scores_wsl_path = f"{wsl_output_dir}/ranking_debug.json"
            scores_result = subprocess.run(
                ["wsl", "-d", WSL_DISTRIBUTION, "--", "cat", scores_wsl_path],
                capture_output=True,
                text=True,
                timeout=10
            )
            if scores_result.returncode == 0:
                try:
                    confidence = json.loads(scores_result.stdout)
                except:
                    pass
            
            return {
                "status": "success",
                "pdb_content": pdb_content,
                "pdb_length": len(pdb_content),
                "confidence": confidence,
                "output_dir": wsl_output_dir,
                "files": result_files.stdout
            }
        else:
            return {
                "status": "error",
                "message": result.stderr[:1000] if result.stderr else "Unknown error",
                "stdout": result.stdout[:500] if result.stdout else ""
            }
            
    except subprocess.TimeoutExpired:
        return {"status": "error", "message": "AlphaFold3 timeout (max 2 hours)"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def run_alphafold3_from_sequence(
    sequence: str,
    protein_name: str = "protein",
    output_dir: str = None
) -> Dict:
    """从氨基酸序列运行AlphaFold3"""
    fasta_content = f">{protein_name}\n{sequence}"
    
    if output_dir is None:
        output_dir = tempfile.mkdtemp()
    
    return run_alphafold3(fasta_content, output_dir)

class PredictRequest(BaseModel):
    sequence: str = Field(..., description="氨基酸序列")
    protein_name: str = Field(default="protein", description="蛋白质名称")
    model_preset: str = Field(default="monomer", description="模型预设: monomer, multimer")
    use_gpu: bool = Field(default=True, description="是否使用GPU")

class FastaRequest(BaseModel):
    fasta_content: str = Field(..., description="FASTA格式内容")
    model_preset: str = Field(default="monomer", description="模型预设")

@router.get("/status")
async def alphafold_local_status():
    """检查本地AlphaFold3状态"""
    status = check_wsl_alphafold()
    return {
        "status": "available" if status.get("script_exists") else "unavailable",
        "wsl_distribution": WSL_DISTRIBUTION,
        "alphafold_path": ALPHAFOLD3_PATH,
        "details": status
    }

@router.post("/predict")
async def predict_structure(request: PredictRequest):
    """
    使用本地AlphaFold3预测蛋白质结构
    
    输入氨基酸序列，返回预测的3D结构
    """
    if not request.sequence:
        raise HTTPException(status_code=400, detail="Sequence is required")
    
    valid_chars = set("ACDEFGHIKLMNPQRSTVWY")
    seq_upper = request.sequence.upper()
    invalid = set(seq_upper) - valid_chars
    
    if invalid:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid amino acid characters: {invalid}"
        )
    
    result = run_alphafold3_from_sequence(
        request.sequence,
        request.protein_name
    )
    
    if result.get("status") == "success":
        return {
            "status": "success",
            "protein_name": request.protein_name,
            "sequence_length": len(request.sequence),
            "pdb_content": result.get("pdb_content"),
            "pdb_length": result.get("pdb_length", 0),
            "confidence": result.get("confidence", {}),
            "source": "local_alphafold3_wsl"
        }
    else:
        raise HTTPException(
            status_code=500,
            detail=result.get("message", "Prediction failed")
        )

@router.post("/predict_fasta")
async def predict_from_fasta(request: FastaRequest):
    """从FASTA格式预测结构"""
    with tempfile.TemporaryDirectory() as temp_dir:
        result = run_alphafold3(
            request.fasta_content,
            temp_dir,
            request.model_preset
        )
        
        return result

@router.post("/batch_predict")
async def batch_predict(sequences: List[Dict]):
    """批量预测多个蛋白质结构"""
    results = []
    
    for seq_info in sequences:
        name = seq_info.get("name", "protein")
        sequence = seq_info.get("sequence", "")
        
        if sequence:
            result = run_alphafold3_from_sequence(sequence, name)
            results.append({
                "name": name,
                "result": result
            })
    
    return {
        "total": len(sequences),
        "results": results
    }

@router.get("/health")
async def alphafold_local_health():
    """健康检查"""
    status = check_wsl_alphafold()
    return {
        "status": "healthy" if status.get("wsl_available") else "unhealthy",
        "wsl_available": status.get("wsl_available", False),
        "alphafold_available": status.get("script_exists", False)
    }
