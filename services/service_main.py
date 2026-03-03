"""
AIDD 主服务入口 - 完整版本
整合: AlphaGenome + AlphaFold(DB+本地) + 薛定谔 + VINA + ADMET + DrugEngine
"""

import os
import sys
import time
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_dir)

app = FastAPI(
    title="AIDD Platform - 完整版",
    description="""
## AI驱动药物发现平台

### 核心功能
- **AlphaGenome**: 基因功能预测、靶点选择 (UniProt + Ensembl API)
- **AlphaFold DB**: 从AlphaFold数据库获取蛋白质结构
- **AlphaFold 本地**: 通过WSL调用本地AlphaFold3
- **薛定谔**: Glide对接、QikProp ADMET、LigPrep
- **VINA**: 分子对接与亲和力预测
- **ADMET**: 药物性质预测 (RDKit真实计算)
- **DrugEngine**: 药物生成与优化

### 支持的基因
EGFR, KRAS, ALK, BRAF, MET, ROS1, RET, HER2, TP53, BRCA1

### 数据来源
- UniProt API: 蛋白质信息
- Ensembl API: 基因信息  
- AlphaFold DB: 蛋白质结构
- 薛定谔软件: 分子对接、ADMET
- 本地AlphaFold3: 结构预测
    """,
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SERVICES_STATUS = {
    "alphagenome": False,
    "alphafold": False,
    "alphafold_local": False,
    "schrodinger": False,
    "vina": False,
    "admet": False,
    "drug_engine": False,
    "orchestration": False,
    "diffusion": False,
    "precision_medicine": False
}

print("\n" + "="*60)
print("AIDD Platform - Loading Services")
print("="*60)

try:
    from services.service_alphagenome import router as alphagenome_router
    app.include_router(alphagenome_router)
    SERVICES_STATUS["alphagenome"] = True
    print("✓ AlphaGenome service loaded")
except Exception as e:
    print(f"✗ AlphaGenome failed: {e}")

try:
    from services.service_alphafold import router as alphafold_router
    app.include_router(alphafold_router)
    SERVICES_STATUS["alphafold"] = True
    print("✓ AlphaFold DB service loaded")
except Exception as e:
    print(f"✗ AlphaFold DB failed: {e}")

try:
    from services.service_alphafold_local import router as alphafold_local_router
    app.include_router(alphafold_local_router)
    SERVICES_STATUS["alphafold_local"] = True
    print("✓ AlphaFold Local (WSL) service loaded")
except Exception as e:
    print(f"✗ AlphaFold Local failed: {e}")

try:
    from services.service_schrodinger import router as schrodinger_router
    app.include_router(schrodinger_router)
    SERVICES_STATUS["schrodinger"] = True
    print("✓ Schrodinger service loaded")
except Exception as e:
    print(f"✗ Schrodinger failed: {e}")

try:
    from vina_affinity_predictor import VinaAffinityPredictor
    SERVICES_STATUS["vina"] = True
    print("✓ VINA predictor loaded")
except Exception as e:
    print(f"✗ VINA failed: {e}")

try:
    from admet_predictor import ADMETPredictor
    SERVICES_STATUS["admet"] = True
    print("✓ ADMET predictor loaded")
except Exception as e:
    print(f"✗ ADMET failed: {e}")

try:
    from services.service_drug_engine import router as drug_engine_router
    app.include_router(drug_engine_router)
    SERVICES_STATUS["drug_engine"] = True
    print("✓ DrugEngine service loaded")
except Exception as e:
    print(f"✗ DrugEngine failed: {e}")

try:
    from services.service_orchestration import router as orchestration_router
    app.include_router(orchestration_router)
    SERVICES_STATUS["orchestration"] = True
    print("✓ Orchestration service loaded")
except Exception as e:
    print(f"✗ Orchestration failed: {e}")

try:
    import torch
    from diffusion_generator import DiffusionMoleculeGenerator
    SERVICES_STATUS["diffusion"] = True
    print("✓ Diffusion model available (PyTorch)")
except Exception as e:
    print(f"✗ Diffusion not available: {e}")

try:
    from services.service_precision_medicine import router as precision_medicine_router
    app.include_router(precision_medicine_router)
    SERVICES_STATUS["precision_medicine"] = True
    print("✓ Precision Medicine service loaded")
except Exception as e:
    print(f"✗ Precision Medicine failed: {e}")

print("="*60 + "\n")

from services.frontend import HTML_CONTENT

@app.get("/", response_class=HTMLResponse)
async def root():
    """返回前端页面"""
    return HTMLResponse(content=HTML_CONTENT)

@app.get("/api")
async def api_info():
    """API信息"""
    return {
        "service": "AIDD Platform",
        "version": "2.0.0",
        "mode": "full_integration",
        "message": "AI驱动药物发现平台",
        "endpoints": {
            "frontend": "/",
            "docs": "/docs",
            "health": "/health",
            "alphagenome": "/alphagenome",
            "alphafold_db": "/alphafold",
            "alphafold_local": "/alphafold_local",
            "schrodinger": "/schrodinger",
            "drug_engine": "/drug_engine",
            "orchestration": "/orchestration",
            "precision_medicine": "/precision_medicine"
        }
    }

@app.get("/health")
async def health():
    """健康检查"""
    services = {}
    
    try:
        from rdkit import Chem
        services["rdkit"] = "available"
    except:
        services["rdkit"] = "not_available"
    
    try:
        import torch
        services["pytorch"] = "available"
    except:
        services["pytorch"] = "not_available"
    
    try:
        import numpy
        services["numpy"] = "available"
    except:
        services["numpy"] = "not_available"
    
    try:
        import requests
        services["requests"] = "available"
    except:
        services["requests"] = "not_available"
    
    services["alphagenome"] = "available" if SERVICES_STATUS["alphagenome"] else "not_loaded"
    services["alphafold"] = "available" if SERVICES_STATUS["alphafold"] else "not_loaded"
    services["alphafold_local"] = "available" if SERVICES_STATUS["alphafold_local"] else "not_loaded"
    services["schrodinger"] = "available" if SERVICES_STATUS["schrodinger"] else "not_loaded"
    services["vina"] = "available" if SERVICES_STATUS["vina"] else "not_loaded"
    services["admet"] = "available" if SERVICES_STATUS["admet"] else "not_loaded"
    services["drug_engine"] = "available" if SERVICES_STATUS["drug_engine"] else "not_loaded"
    services["orchestration"] = "available" if SERVICES_STATUS["orchestration"] else "not_loaded"
    services["diffusion"] = "available" if SERVICES_STATUS["diffusion"] else "not_loaded"
    services["precision_medicine"] = "available" if SERVICES_STATUS["precision_medicine"] else "not_loaded"
    
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "services": services
    }

@app.get("/test_rdkit")
async def test_rdkit():
    """测试RDKit计算"""
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors
        from rdkit.Chem.QED import qed
        
        aspirin = "CC(=O)Oc1ccccc1C(=O)O"
        mol = Chem.MolFromSmiles(aspirin)
        
        if mol:
            return {
                "status": "success",
                "test_molecule": "Aspirin",
                "smiles": aspirin,
                "mw": round(Descriptors.MolWt(mol), 2),
                "logp": round(Descriptors.MolLogP(mol), 2),
                "qed": round(qed(mol), 3),
                "message": "RDKit计算正常"
            }
        else:
            return {"status": "error", "message": "无法解析分子"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/test_alphafold")
async def test_alphafold():
    """测试AlphaFold DB连接"""
    try:
        from services.service_alphafold import fetch_alphafold_structure
        
        result = fetch_alphafold_structure("P00533")
        
        if result.get("status") == "success":
            return {
                "status": "success",
                "uniprot_id": "P00533",
                "protein": "EGFR",
                "pdb_length": result.get("pdb_length", 0),
                "confidence": result.get("confidence_scores", {}),
                "message": "AlphaFold DB连接正常"
            }
        else:
            return {"status": "error", "message": result.get("message", "Unknown error")}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/test_schrodinger")
async def test_schrodinger():
    """测试薛定谔软件"""
    try:
        from services.service_schrodinger import check_schrodinger_available
        
        result = check_schrodinger_available()
        
        return {
            "status": "available" if any(result.values()) else "unavailable",
            "modules": result,
            "message": "薛定谔软件检查完成"
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/test_alphafold_local")
async def test_alphafold_local():
    """测试本地AlphaFold"""
    try:
        from services.service_alphafold_local import check_wsl_alphafold
        
        result = check_wsl_alphafold()
        
        return {
            "status": "available" if result.get("script_exists") else "unavailable",
            "details": result,
            "message": "本地AlphaFold检查完成"
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/available_genes")
async def list_genes():
    """列出所有支持的基因"""
    genes = {}
    
    try:
        from services.service_alphagenome import GENE_DATABASE
        genes["alphagenome"] = list(GENE_DATABASE.keys())
    except:
        genes["alphagenome"] = []
    
    try:
        from services.service_alphafold import GENE_TO_UNIPROT
        genes["alphafold"] = list(GENE_TO_UNIPROT.keys())
    except:
        genes["alphafold"] = []
    
    try:
        from services.service_drug_engine import SEED_DRUGS
        genes["drug_engine"] = list(SEED_DRUGS.keys())
    except:
        genes["drug_engine"] = []
    
    all_genes = set()
    for g in genes.values():
        all_genes.update(g)
    
    return {
        "total": len(all_genes),
        "genes": sorted(list(all_genes)),
        "by_service": genes
    }

if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*60)
    print("Starting AIDD Platform on http://localhost:8004")
    print("Web Interface: http://localhost:8004")
    print("API Documentation: http://localhost:8004/docs")
    print("="*60 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=8004)
