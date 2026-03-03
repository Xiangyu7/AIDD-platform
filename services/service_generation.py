from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
import sys
import os

services_dir = os.path.dirname(__file__)
project_dir = os.path.dirname(services_dir)
sys.path.insert(0, project_dir)
sys.path.insert(0, services_dir)

app = FastAPI(
    title="AIDD Molecule Generation Service",
    description="分子生成API - SMILES生成、3D分子生成、基团改造",
    version="1.0.0"
)

class GenerateRequest(BaseModel):
    num_samples: int = Field(default=50, ge=1, le=500)
    seed: Optional[int] = None
    target_mw: Optional[tuple] = None
    target_logp: Optional[tuple] = None
    reference_smiles: Optional[str] = None
    pocket_center: Optional[List[float]] = None

class GenerateResponse(BaseModel):
    success: bool
    message: str
    molecules: Optional[List[Dict]] = None
    count: int = 0

class ModifyRequest(BaseModel):
    smiles: str
    modification_type: str = "r_group"
    num_variants: int = Field(default=10, ge=1, le=100)

class ModifyResponse(BaseModel):
    success: bool
    message: str
    variants: Optional[List[Dict]] = None
    count: int = 0

diffusion_gen = None
smiles_gen = None

def load_generators():
    try:
        from diffusion_generator import DiffusionMoleculeGenerator
        return DiffusionMoleculeGenerator()
    except Exception as e:
        print(f"Error loading diffusion generator: {e}")
        return None

def load_smiles_generator():
    try:
        from smiles_generator import SMILESGenerator
        return SMILESGenerator()
    except Exception as e:
        print(f"Error loading SMILES generator: {e}")
        return None

try:
    diffusion_gen = load_generators()
    smiles_gen = load_smiles_generator()
except Exception as e:
    print(f"Error initializing generators: {e}")

@app.get("/")
async def root():
    return {"message": "AIDD Molecule Generation Service", "status": "running", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "generation",
        "diffusion_generator": diffusion_gen is not None,
        "smiles_generator": smiles_gen is not None
    }

@app.post("/generate/smiles", response_model=GenerateResponse)
async def generate_smiles(request: GenerateRequest):
    """基于扩散模型生成SMILES分子"""
    import numpy as np
    
    try:
        if not diffusion_gen:
            return GenerateResponse(
                success=False,
                message="Diffusion generator not available",
                count=0
            )
        
        if request.seed is not None:
            np.random.seed(request.seed)
        
        mw_range = None
        if request.target_mw:
            mw_range = tuple(request.target_mw)
        
        logp_range = None
        if request.target_logp:
            logp_range = tuple(request.target_logp)
        
        center = None
        if request.pocket_center:
            import numpy as np
            center = np.array(request.pocket_center)
        
        smiles_list = diffusion_gen.generate(
            num_samples=request.num_samples,
            target_mw=mw_range,
            target_logp=logp_range,
            pocket_center=center
        )
        
        molecules = []
        from rdkit import Chem
        
        for smi in smiles_list:
            try:
                mol = Chem.MolFromSmiles(smi)
                if mol:
                    mw = Chem.Descriptors.MolWt(mol)
                    logp = Chem.Descriptors.MolLogP(mol)
                    molecules.append({
                        "smiles": smi,
                        "molecular_weight": round(mw, 2),
                        "logp": round(logp, 2)
                    })
            except:
                molecules.append({
                    "smiles": smi,
                    "molecular_weight": 0,
                    "logp": 0
                })
        
        return GenerateResponse(
            success=True,
            message=f"生成了 {len(molecules)} 个分子",
            molecules=molecules,
            count=len(molecules)
        )
        
    except Exception as e:
        return GenerateResponse(
            success=False,
            message=f"Error: {str(e)}",
            count=0
        )

@app.post("/generate/conditional", response_model=GenerateResponse)
async def generate_conditional(
    reference_smiles: str,
    num_samples: int = 50,
    seed: Optional[int] = None
):
    """基于参考分子条件生成"""
    import numpy as np
    
    try:
        if not diffusion_gen:
            return GenerateResponse(
                success=False,
                message="Generator not available",
                count=0
            )
        
        if seed is not None:
            np.random.seed(seed)
        
        from rdkit import Chem
        ref_mol = Chem.MolFromSmiles(reference_smiles)
        if not ref_mol:
            return GenerateResponse(
                success=False,
                message="Invalid reference SMILES",
                count=0
            )
        
        mw = Chem.Descriptors.MolWt(ref_mol)
        logp = Chem.Descriptors.MolLogP(ref_mol)
        
        mw_range = (max(100, mw - 100), mw + 100)
        logp_range = (max(0, logp - 2), logp + 2)
        
        smiles_list = diffusion_gen.generate(
            num_samples=num_samples,
            target_mw=mw_range,
            target_logp=logp_range
        )
        
        molecules = []
        for smi in smiles_list:
            try:
                mol = Chem.MolFromSmiles(smi)
                if mol:
                    molecules.append({
                        "smiles": smi,
                        "molecular_weight": round(Chem.Descriptors.MolWt(mol), 2),
                        "logp": round(Chem.Descriptors.MolLogP(mol), 2)
                    })
            except:
                pass
        
        return GenerateResponse(
            success=True,
            message=f"基于参考分子生成了 {len(molecules)} 个类似物",
            molecules=molecules,
            count=len(molecules)
        )
        
    except Exception as e:
        return GenerateResponse(
            success=False,
            message=f"Error: {str(e)}",
            count=0
        )

@app.post("/modify/r_group", response_model=ModifyResponse)
async def modify_r_group(request: ModifyRequest):
    """R基团替换"""
    try:
        if not diffusion_gen:
            return ModifyResponse(
                success=False,
                message="Generator not available",
                count=0
            )
        
        variants = diffusion_gen.r_group_replacement(
            request.smiles,
            num_variants=request.num_variants
        )
        
        return ModifyResponse(
            success=True,
            message=f"生成了 {len(variants)} 个R基团变体",
            variants=variants,
            count=len(variants)
        )
        
    except Exception as e:
        return ModifyResponse(
            success=False,
            message=f"Error: {str(e)}",
            count=0
        )

@app.post("/modify/scaffold_hopping", response_model=ModifyResponse)
async def scaffold_hopping(request: ModifyRequest):
    """骨架跃迁"""
    try:
        if not diffusion_gen:
            return ModifyResponse(
                success=False,
                message="Generator not available",
                count=0
            )
        
        variants = diffusion_gen.scaffold_hopping(
            request.smiles,
            num_variants=request.num_variants
        )
        
        return ModifyResponse(
            success=True,
            message=f"生成了 {len(variants)} 个骨架跃迁产物",
            variants=variants,
            count=len(variants)
        )
        
    except Exception as e:
        return ModifyResponse(
            success=False,
            message=f"Error: {str(e)}",
            count=0
        )

@app.get("/generators/info")
async def generators_info():
    """获取生成器信息"""
    return {
        "diffusion_generator": {
            "available": diffusion_gen is not None,
            "description": "基于扩散模型的分子生成器"
        },
        "smiles_generator": {
            "available": smiles_gen is not None,
            "description": "基于语言模型的SMILES生成器"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
