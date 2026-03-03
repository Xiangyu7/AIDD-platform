from fastapi import FastAPI, HTTPException, UploadFile, File, Form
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
    title="AIDD Model Inference Service",
    description="模型推理API - ADMET预测、结合亲和力预测",
    version="1.0.0"
)

class ADMETRequest(BaseModel):
    smiles: Optional[str] = None
    sdf_content: Optional[str] = None

class ADMETResponse(BaseModel):
    success: bool
    message: str
    predictions: Optional[Dict] = None

class AffinityRequest(BaseModel):
    protein_pdb: str
    ligand_smiles: str
    pocket_center: Optional[List[float]] = None
    pocket_radius: float = 10.0

class AffinityResponse(BaseModel):
    success: bool
    message: str
    predictions: Optional[Dict] = None

admet_model = None
affinity_model = None

def load_admet_model():
    try:
        from admet_predictor import ADMETPredictor
        return ADMETPredictor()
    except Exception as e:
        print(f"Error loading ADMET model: {e}")
        return None

def load_affinity_model():
    try:
        from affinity_predictor import AffinityPredictor
        return AffinityPredictor()
    except Exception as e:
        print(f"Error loading Affinity model: {e}")
        return None

try:
    admet_model = load_admet_model()
    affinity_model = load_affinity_model()
except Exception as e:
    print(f"Error initializing models: {e}")

@app.get("/")
async def root():
    return {"message": "AIDD Model Inference Service", "status": "running", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "inference",
        "admet_model": admet_model is not None,
        "affinity_model": affinity_model is not None
    }

@app.post("/predict/admet", response_model=ADMETResponse)
async def predict_admet(
    smiles: Optional[str] = Form(None),
    sdf_file: UploadFile = File(None)
):
    """预测分子的ADMET性质"""
    try:
        if not admet_model:
            return ADMETResponse(
                success=False,
                message="ADMET model not available"
            )
        
        mol_smiles = smiles
        
        if sdf_file:
            content = await sdf_file.read()
            try:
                from rdkit import Chem
                suppl = Chem.ForwardSDSupplier(content)
                mol = next(suppl)
                if mol:
                    mol_smiles = Chem.MolToSmiles(mol)
            except:
                mol_smiles = content.decode('utf-8')
        
        if not mol_smiles:
            raise HTTPException(status_code=400, detail="Please provide SMILES or SDF")
        
        predictions = admet_model.predict(mol_smiles)
        
        return ADMETResponse(
            success=True,
            message="ADMET prediction completed",
            predictions=predictions
        )
        
    except Exception as e:
        return ADMETResponse(
            success=False,
            message=f"Error: {str(e)}"
        )

@app.post("/predict/affinity", response_model=AffinityResponse)
async def predict_affinity(
    protein_pdb: str = Form(...),
    ligand_smiles: str = Form(...),
    pocket_center: Optional[str] = Form(None),
    pocket_radius: float = Form(10.0)
):
    """预测配体与蛋白的结合亲和力"""
    import tempfile
    import numpy as np
    
    try:
        if not affinity_model:
            return AffinityResponse(
                success=False,
                message="Affinity model not available"
            )
        
        center = None
        if pocket_center:
            try:
                center = [float(x) for x in pocket_center.split(',')]
            except:
                pass
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.pdb', delete=False) as tmp:
            tmp.write(protein_pdb)
            tmp_protein = tmp.name
        
        try:
            predictions = affinity_model.predict_affinity(
                tmp_protein,
                ligand_smiles,
                center,
                pocket_radius
            )
            
            return AffinityResponse(
                success=True,
                message="Affinity prediction completed",
                predictions=predictions
            )
        finally:
            if os.path.exists(tmp_protein):
                os.remove(tmp_protein)
                
    except Exception as e:
        return AffinityResponse(
            success=False,
            message=f"Error: {str(e)}"
        )

@app.post("/batch/admet")
async def batch_predict_admet(smiles_list: List[str]):
    """批量预测多个分子的ADMET性质"""
    results = []
    
    if not admet_model:
        return {"success": False, "message": "ADMET model not available"}
    
    for smi in smiles_list:
        try:
            predictions = admet_model.predict(smi)
            results.append({
                "smiles": smi,
                "success": True,
                "predictions": predictions
            })
        except Exception as e:
            results.append({
                "smiles": smi,
                "success": False,
                "error": str(e)
            })
    
    return {
        "success": True,
        "results": results,
        "total": len(results)
    }

@app.get("/models/info")
async def models_info():
    """获取模型信息"""
    return {
        "admet_model": {
            "available": admet_model is not None,
            "description": "ADMET性质预测模型"
        },
        "affinity_model": {
            "available": affinity_model is not None,
            "description": "结合亲和力预测模型"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
