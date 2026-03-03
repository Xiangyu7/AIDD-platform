"""
服务编排层 - 真实计算版本
整合所有服务的完整工作流
"""

import os
import sys
import json
import uuid
import time
import asyncio
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, BackgroundTasks

router = APIRouter(prefix="/orchestration", tags=["Orchestration"])

ORCHESTRATION_STATUS = {}

try:
    sys.path.insert(0, 'G:/AIDD-advanced')
    from services.service_alphagenome import (
        GENE_DATABASE, 
        analyze_dna_sequence, 
        predict_pathogenic_regions,
        fetch_uniprot_data,
        fetch_ensembl_data
    )
    ALPHAGENOME_AVAILABLE = True
except Exception as e:
    print(f"AlphaGenome import error: {e}")
    ALPHAGENOME_AVAILABLE = False

try:
    from services.service_alphafold import (
        fetch_alphafold_structure,
        fetch_rcsb_pdb,
        fetch_uniprot_protein,
        search_uniprot_by_gene,
        get_protein_binding_sites,
        predict_binding_pocket,
        GENE_TO_UNIPROT
    )
    ALPHAFOLD_AVAILABLE = True
except Exception as e:
    print(f"AlphaFold import error: {e}")
    ALPHAFOLD_AVAILABLE = False

try:
    from vina_affinity_predictor import VinaAffinityPredictor
    VINA_AVAILABLE = True
except Exception as e:
    print(f"VINA import error: {e}")
    VINA_AVAILABLE = False

try:
    from admet_predictor import ADMETPredictor
    ADMET_AVAILABLE = True
    admet_predictor = ADMETPredictor()
except Exception as e:
    print(f"ADMET import error: {e}")
    ADMET_AVAILABLE = False
    admet_predictor = None

try:
    from services.service_drug_engine import (
        SEED_DRUGS,
        rule_based_mutation,
        predict_admet_real,
        predict_vina_real,
        simple_affinity_estimate
    )
    DRUG_ENGINE_AVAILABLE = True
except Exception as e:
    print(f"Drug engine import error: {e}")
    DRUG_ENGINE_AVAILABLE = False

class FullPipelineRequest(BaseModel):
    gene_name: str = Field(..., description="目标基因名称")
    dna_sequence: Optional[str] = Field(None, description="DNA序列（可选）")
    seed_smiles: Optional[str] = Field(None, description="种子药物SMILES（可选）")
    num_candidates: int = Field(10, description="生成候选数量")

class FullPipelineResponse(BaseModel):
    job_id: str
    status: str
    message: str
    results: Optional[Dict] = None

async def run_gene_analysis(gene_name: str, dna_sequence: str = None) -> Dict:
    """运行基因分析 - 真实数据"""
    result = {
        "gene_name": gene_name,
        "source": "real_data",
        "timestamp": time.time()
    }
    
    if ALPHAGENOME_AVAILABLE:
        gene_info = GENE_DATABASE.get(gene_name.upper(), {})
        result["gene_database"] = gene_info
        
        if gene_info.get("uniprot_id"):
            uniprot_data = fetch_uniprot_data(gene_info["uniprot_id"])
            result["uniprot_data"] = uniprot_data
        
        ensembl_data = fetch_ensembl_data(gene_name)
        result["ensembl_data"] = ensembl_data
        
        if dna_sequence:
            seq_analysis = analyze_dna_sequence(dna_sequence)
            result["sequence_analysis"] = seq_analysis
            
            pathogenic = predict_pathogenic_regions(dna_sequence, gene_name)
            result["pathogenic_regions"] = pathogenic
    
    return result

async def run_protein_structure(gene_name: str) -> Dict:
    """获取蛋白质结构 - 真实数据"""
    result = {
        "gene_name": gene_name,
        "source": "real_data",
        "timestamp": time.time()
    }
    
    if ALPHAFOLD_AVAILABLE:
        uniprot_id = GENE_TO_UNIPROT.get(gene_name.upper())
        
        if not uniprot_id:
            search_result = search_uniprot_by_gene(gene_name)
            if search_result.get("best_match"):
                uniprot_id = search_result["best_match"]["uniprot_id"]
        
        if uniprot_id:
            result["uniprot_id"] = uniprot_id
            
            af_result = fetch_alphafold_structure(uniprot_id)
            if af_result.get("status") == "success":
                result["structure_source"] = "alphafold_db"
                result["pdb_available"] = True
                result["pdb_length"] = af_result.get("pdb_length", 0)
                result["confidence_scores"] = af_result.get("confidence_scores")
                result["pdb_content"] = af_result.get("pdb_content")
                
                protein_info = fetch_uniprot_protein(uniprot_id)
                result["protein_info"] = protein_info
                
                binding_sites = get_protein_binding_sites(uniprot_id)
                result["binding_sites"] = binding_sites
                
                if af_result.get("pdb_content"):
                    pocket = predict_binding_pocket(af_result["pdb_content"])
                    result["predicted_pocket"] = pocket.get("binding_pocket")
            else:
                result["structure_source"] = "not_found"
                result["pdb_available"] = False
    
    return result

async def run_drug_generation(
    gene_name: str, 
    seed_smiles: str = None,
    pdb_content: str = None,
    pocket_center: List[float] = None,
    num_candidates: int = 10
) -> Dict:
    """运行药物生成 - 真实计算"""
    result = {
        "gene_name": gene_name,
        "source": "real_calculation",
        "timestamp": time.time()
    }
    
    if not seed_smiles and DRUG_ENGINE_AVAILABLE:
        gene_drugs = SEED_DRUGS.get(gene_name.upper(), {})
        if gene_drugs:
            seed_smiles = list(gene_drugs.values())[0]
            result["seed_drug"] = list(gene_drugs.keys())[0]
    
    if not seed_smiles:
        result["error"] = "No seed SMILES available for this gene"
        return result
    
    result["seed_smiles"] = seed_smiles
    
    candidates = []
    
    if DRUG_ENGINE_AVAILABLE:
        candidates = rule_based_mutation(seed_smiles, num_candidates)
    else:
        candidates = [seed_smiles]
    
    result["candidates_generated"] = len(candidates)
    
    evaluated = []
    for smi in candidates:
        if ADMET_AVAILABLE and admet_predictor:
            admet_result = admet_predictor.predict(smi)
            
            if "error" not in admet_result:
                affinity = simple_affinity_estimate(smi)
                
                qed = admet_result.get("qed", {}).get("qed", 0.5)
                toxicity = 0.3 if admet_result.get("pains", {}).get("pains_flag") else 0.1
                solubility = admet_result.get("solubility", {}).get("log_s", -3)
                lipophilicity = admet_result.get("physicochemical", {}).get("logp", 2)
                
                score = (
                    0.3 * max(0, (10 + affinity) / 10) +
                    0.3 * qed +
                    0.2 * (1 - toxicity) +
                    0.2 * (1 - lipophilicity / 10)
                )
                
                evaluated.append({
                    "smiles": smi,
                    "affinity": affinity,
                    "qed": qed,
                    "toxicity": toxicity,
                    "solubility": solubility,
                    "lipophilicity": lipophilicity,
                    "overall_score": round(score, 3),
                    "lipinski_passes": admet_result.get("lipinski", {}).get("passes", False),
                    "pains_flag": admet_result.get("pains", {}).get("pains_flag", False),
                    "herg_risk": admet_result.get("herg", {}).get("herg_risk", "unknown")
                })
    
    evaluated.sort(key=lambda x: x["overall_score"], reverse=True)
    
    result["top_candidates"] = evaluated[:5]
    result["best_candidate"] = evaluated[0] if evaluated else None
    
    return result

async def run_full_pipeline(
    job_id: str,
    gene_name: str,
    dna_sequence: str = None,
    seed_smiles: str = None,
    num_candidates: int = 10
):
    """运行完整流程"""
    try:
        ORCHESTRATION_STATUS[job_id] = {
            "status": "running",
            "stage": "gene_analysis",
            "progress": 0,
            "started_at": time.time()
        }
        
        gene_result = await run_gene_analysis(gene_name, dna_sequence)
        ORCHESTRATION_STATUS[job_id]["gene_analysis"] = gene_result
        ORCHESTRATION_STATUS[job_id]["progress"] = 33
        
        ORCHESTRATION_STATUS[job_id]["stage"] = "protein_structure"
        await asyncio.sleep(0.1)
        
        protein_result = await run_protein_structure(gene_name)
        ORCHESTRATION_STATUS[job_id]["protein_structure"] = protein_result
        ORCHESTRATION_STATUS[job_id]["progress"] = 66
        
        ORCHESTRATION_STATUS[job_id]["stage"] = "drug_generation"
        await asyncio.sleep(0.1)
        
        pdb_content = protein_result.get("pdb_content")
        pocket_center = protein_result.get("predicted_pocket", {}).get("center")
        
        drug_result = await run_drug_generation(
            gene_name,
            seed_smiles,
            pdb_content,
            pocket_center,
            num_candidates
        )
        ORCHESTRATION_STATUS[job_id]["drug_generation"] = drug_result
        ORCHESTRATION_STATUS[job_id]["progress"] = 100
        
        ORCHESTRATION_STATUS[job_id]["status"] = "completed"
        ORCHESTRATION_STATUS[job_id]["completed_at"] = time.time()
        ORCHESTRATION_STATUS[job_id]["elapsed"] = time.time() - ORCHESTRATION_STATUS[job_id]["started_at"]
        
    except Exception as e:
        ORCHESTRATION_STATUS[job_id]["status"] = "error"
        ORCHESTRATION_STATUS[job_id]["error"] = str(e)

@router.post("/full_pipeline", response_model=FullPipelineResponse)
async def start_full_pipeline(
    request: FullPipelineRequest,
    background_tasks: BackgroundTasks
):
    """
    启动完整的药物发现流程 - 真实计算
    
    流程:
    1. 基因分析 (AlphaGenome + UniProt + Ensembl)
    2. 蛋白质结构获取 (AlphaFold DB)
    3. 药物生成与优化 (RDKit + ADMET)
    """
    job_id = f"pipeline_{uuid.uuid4().hex[:8]}"
    
    ORCHESTRATION_STATUS[job_id] = {
        "status": "pending",
        "gene_name": request.gene_name,
        "created_at": time.time()
    }
    
    background_tasks.add_task(
        run_full_pipeline,
        job_id,
        request.gene_name,
        request.dna_sequence,
        request.seed_smiles,
        request.num_candidates
    )
    
    return FullPipelineResponse(
        job_id=job_id,
        status="started",
        message=f"Pipeline started for gene {request.gene_name}. Use /status/{job_id} to check progress."
    )

@router.get("/status/{job_id}")
async def get_job_status(job_id: str):
    """获取任务状态"""
    if job_id not in ORCHESTRATION_STATUS:
        raise HTTPException(status_code=404, detail="Job not found")
    
    status = ORCHESTRATION_STATUS[job_id].copy()
    
    if "pdb_content" in status.get("protein_structure", {}):
        del status["protein_structure"]["pdb_content"]
    
    return status

@router.get("/result/{job_id}")
async def get_job_result(job_id: str):
    """获取完整结果"""
    if job_id not in ORCHESTRATION_STATUS:
        raise HTTPException(status_code=404, detail="Job not found")
    
    status = ORCHESTRATION_STATUS[job_id]
    
    if status["status"] != "completed":
        return {
            "job_id": job_id,
            "status": status["status"],
            "progress": status.get("progress", 0),
            "message": "Job not completed yet"
        }
    
    return {
        "job_id": job_id,
        "status": "completed",
        "elapsed": status.get("elapsed", 0),
        "gene_analysis": status.get("gene_analysis", {}),
        "protein_structure": {
            k: v for k, v in status.get("protein_structure", {}).items()
            if k != "pdb_content"
        },
        "drug_generation": status.get("drug_generation", {})
    }

@router.post("/quick_analysis/{gene_name}")
async def quick_gene_analysis(gene_name: str):
    """
    快速基因分析 - 真实数据
    
    返回基因信息、蛋白质结构和推荐药物
    """
    result = {
        "gene_name": gene_name,
        "timestamp": time.time()
    }
    
    if ALPHAGENOME_AVAILABLE:
        gene_info = GENE_DATABASE.get(gene_name.upper(), {})
        if gene_info:
            result["gene_info"] = gene_info
        else:
            raise HTTPException(status_code=404, detail=f"Gene {gene_name} not in database")
    
    if ALPHAFOLD_AVAILABLE:
        uniprot_id = GENE_TO_UNIPROT.get(gene_name.upper())
        if uniprot_id:
            af_result = fetch_alphafold_structure(uniprot_id)
            if af_result.get("status") == "success":
                result["structure_available"] = True
                result["confidence"] = af_result.get("confidence_scores", {}).get("mean_plddt", 0)
                result["uniprot_id"] = uniprot_id
            else:
                result["structure_available"] = False
    
    if DRUG_ENGINE_AVAILABLE:
        drugs = SEED_DRUGS.get(gene_name.upper(), {})
        if drugs:
            result["approved_drugs"] = drugs
            result["recommended_seed"] = list(drugs.values())[0]
    
    return result

@router.get("/available_genes")
async def list_available_genes():
    """列出所有可用基因"""
    genes = set()
    
    if ALPHAGENOME_AVAILABLE:
        genes.update(GENE_DATABASE.keys())
    
    if ALPHAFOLD_AVAILABLE:
        genes.update(GENE_TO_UNIPROT.keys())
    
    if DRUG_ENGINE_AVAILABLE:
        genes.update(SEED_DRUGS.keys())
    
    return {
        "total_genes": len(genes),
        "genes": sorted(list(genes))
    }

@router.get("/health")
async def orchestration_health():
    """检查编排服务状态"""
    return {
        "status": "healthy",
        "services": {
            "alphagenome": ALPHAGENOME_AVAILABLE,
            "alphafold": ALPHAFOLD_AVAILABLE,
            "vina": VINA_AVAILABLE,
            "admet": ADMET_AVAILABLE,
            "drug_engine": DRUG_ENGINE_AVAILABLE
        },
        "active_jobs": len([j for j in ORCHESTRATION_STATUS.values() if j.get("status") == "running"]),
        "completed_jobs": len([j for j in ORCHESTRATION_STATUS.values() if j.get("status") == "completed"])
    }
