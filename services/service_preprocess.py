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
    title="AIDD Molecular Preprocessing Service",
    description="分子预处理API - 小分子标准化、质子化、构象优化；蛋白修复、加氢、口袋识别",
    version="1.0.0"
)

class LigandPrepareRequest(BaseModel):
    smiles: Optional[str] = None

class LigandDescriptor(BaseModel):
    canonical_smiles: str
    molecular_weight: float
    logp: float
    tpsa: float
    hbd: int
    hba: int
    num_rotatable_bonds: int
    num_aromatic_rings: int
    formula: str
    num_atoms: int

class LigandPrepareResponse(BaseModel):
    success: bool
    message: str
    descriptors: Optional[LigandDescriptor] = None
    sdf_content: Optional[str] = None

class ProteinPrepareResponse(BaseModel):
    success: bool
    message: str
    pdb_content: Optional[str] = None
    pocket_info: Optional[Dict] = None
    num_residues: Optional[int] = None

def load_ligand_preprocessor():
    try:
        from ligand_preprocessor import LigandPreprocessor
        return LigandPreprocessor()
    except Exception as e:
        print(f"Error loading LigandPreprocessor: {e}")
        return None

def load_protein_preparer():
    try:
        from protein_pocket_preparer import ProteinPocketPreparer
        return ProteinPocketPreparer()
    except Exception as e:
        print(f"Error loading ProteinPocketPreparer: {e}")
        return None

preprocessor = load_ligand_preprocessor()
protein_preparer = load_protein_preparer()

@app.get("/")
async def root():
    return {"message": "AIDD Preprocessing Service", "status": "running", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "preprocess",
        "ligand_preprocessor": preprocessor is not None,
        "protein_preparer": protein_preparer is not None
    }

@app.post("/ligand/prepare", response_model=LigandPrepareResponse)
async def prepare_ligand(
    smiles: Optional[str] = Form(None),
    sdf_file: UploadFile = File(None)
):
    """预处理小分子：标准化、质子化、构象优化"""
    try:
        if not preprocessor:
            return LigandPrepareResponse(
                success=False,
                message="Ligand preprocessor not available"
            )
        
        mol = None
        if sdf_file:
            content = await sdf_file.read()
            try:
                mol = preprocessor.load_from_sdf_string(content.decode('utf-8'))
            except:
                mol = preprocessor.load_from_smiles(content.decode('utf-8'))
        elif smiles:
            mol = preprocessor.load_from_smiles(smiles)
        else:
            raise HTTPException(status_code=400, detail="请提供SMILES或SDF文件")
        
        if mol is None:
            return LigandPrepareResponse(
                success=False,
                message="Failed to parse molecule"
            )
        
        mol = preprocessor.standardize_molecule(mol)
        mol = preprocessor.add_hydrogens(mol)
        
        descriptors = preprocessor.calculate_descriptors(mol)
        
        sdf_output = None
        try:
            sdf_output = preprocessor.mol_to_sdf(mol)
        except:
            pass
        
        return LigandPrepareResponse(
            success=True,
            message="配体预处理成功",
            descriptors=LigandDescriptor(**descriptors),
            sdf_content=sdf_output
        )
        
    except Exception as e:
        return LigandPrepareResponse(
            success=False,
            message=f"Error: {str(e)}"
        )

@app.post("/protein/prepare", response_model=ProteinPrepareResponse)
async def prepare_protein(
    pdb_file: UploadFile = File(...),
    detect_pockets: bool = Form(True)
):
    """预处理蛋白：修复缺失原子、加氢、识别口袋"""
    import tempfile
    
    try:
        if not protein_preparer:
            return ProteinPrepareResponse(
                success=False,
                message="Protein preparer not available"
            )
        
        content = await pdb_file.read()
        pdb_text = content.decode('utf-8')
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.pdb', delete=False) as tmp:
            tmp.write(pdb_text)
            tmp_path = tmp.name
        
        try:
            prepared_pdb, pocket_info = protein_preparer.prepare_and_find_pockets(
                tmp_path,
                use_fpocket=detect_pockets
            )
            
            with open(prepared_pdb, 'r') as f:
                pdb_output = f.read()
            
            num_residues = len([line for line in pdb_output.split('\n') 
                               if line.startswith('ATOM') or line.startswith('HETATM')])
            
            return ProteinPrepareResponse(
                success=True,
                message="蛋白预处理成功",
                pdb_content=pdb_output,
                pocket_info=pocket_info,
                num_residues=num_residues
            )
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            if 'prepared_pdb' in locals() and os.path.exists(prepared_pdb):
                os.remove(prepared_pdb)
                
    except Exception as e:
        return ProteinPrepareResponse(
            success=False,
            message=f"Error: {str(e)}"
        )

@app.post("/batch/ligands")
async def batch_prepare_ligands(smiles_list: List[str]):
    """批量预处理多个配体"""
    results = []
    for smi in smiles_list:
        try:
            if preprocessor:
                mol = preprocessor.load_from_smiles(smi)
                if mol:
                    mol = preprocessor.standardize_molecule(mol)
                    mol = preprocessor.add_hydrogens(mol)
                    descriptors = preprocessor.calculate_descriptors(mol)
                    results.append({
                        "smiles": smi,
                        "success": True,
                        "descriptors": descriptors
                    })
                else:
                    results.append({
                        "smiles": smi,
                        "success": False,
                        "error": "Failed to parse SMILES"
                    })
            else:
                results.append({
                    "smiles": smi,
                    "success": False,
                    "error": "Preprocessor not available"
                })
        except Exception as e:
            results.append({
                "smiles": smi,
                "success": False,
                "error": str(e)
            })
    
    return {"results": results, "total": len(results)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
