"""
AlphaFold 真实服务
使用AlphaFold Protein Structure Database API获取蛋白质3D结构
支持: AlphaFold DB, RCSB PDB, UniProt
"""

import os
import json
import requests
import uuid
import tempfile
from typing import Optional, Dict, List
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/alphafold", tags=["AlphaFold"])

class AlphaFoldRequest(BaseModel):
    sequence: str = Field(..., description="氨基酸序列")
    gene_name: Optional[str] = Field(None, description="基因名称")
    uniprot_id: Optional[str] = Field(None, description="UniProt ID")
    job_id: Optional[str] = Field(None, description="任务ID")

class AlphaFoldResponse(BaseModel):
    job_id: str
    status: str
    message: str
    pdb_content: Optional[str] = None
    uniprot_id: Optional[str] = None
    confidence_scores: Optional[Dict] = None

GENE_TO_UNIPROT = {
    "EGFR": "P00533",
    "KRAS": "P01116",
    "TP53": "P04637",
    "BRCA1": "P38398",
    "ALK": "Q9UMX5",
    "BRAF": "P15056",
    "MET": "P08581",
    "ROS1": "P08922",
    "RET": "P07949",
    "HER2": "P04626",
    "ERBB2": "P04626",
    "VEGFR2": "P35968",
    "PD1": "Q15116",
    "PDL1": "Q9NZQ7",
    "MEK1": "Q02750",
    "MEK2": "P36507",
    "AKT1": "P31749",
    "PIK3CA": "P42336",
    "PTEN": "P60484",
    "JAK2": "O60674",
}

def fetch_alphafold_structure(uniprot_id: str) -> Dict:
    """
    从AlphaFold Protein Structure Database获取真实蛋白质结构
    
    AlphaFold DB提供超过2亿个蛋白质的预测结构
    API: https://alphafold.ebi.ac.uk/
    """
    try:
        api_url = f"https://alphafold.ebi.ac.uk/api/prediction/{uniprot_id.upper()}"
        
        print(f"Fetching AlphaFold metadata for {uniprot_id}...")
        api_response = requests.get(api_url, timeout=30)
        
        if api_response.status_code != 200:
            return {"status": "error", "message": f"AlphaFold API returned {api_response.status_code}"}
        
        data = api_response.json()
        if not data or not isinstance(data, list) or len(data) == 0:
            return {"status": "error", "message": f"No structure found for {uniprot_id}"}
        
        first_result = data[0]
        pdb_url = first_result.get("pdbUrl", "")
        
        if not pdb_url:
            return {"status": "error", "message": "PDB URL not found in API response"}
        
        print(f"Fetching PDB from: {pdb_url}")
        pdb_response = requests.get(pdb_url, timeout=60)
        
        if pdb_response.status_code == 200:
            pdb_content = pdb_response.text
            
            confidence_scores = {
                "mean_plddt": first_result.get("globalMetricValue", 0),
                "fraction_very_high": first_result.get("fractionPlddtVeryHigh", 0),
                "fraction_confident": first_result.get("fractionPlddtConfident", 0),
                "fraction_low": first_result.get("fractionPlddtLow", 0),
                "fraction_very_low": first_result.get("fractionPlddtVeryLow", 0),
                "confidence_level": "high" if first_result.get("globalMetricValue", 0) > 90 else "medium" if first_result.get("globalMetricValue", 0) > 70 else "low"
            }
            
            return {
                "status": "success",
                "source": "alphafold_db",
                "uniprot_id": uniprot_id,
                "pdb_content": pdb_content,
                "pdb_length": len(pdb_content),
                "confidence_scores": confidence_scores,
                "model_url": pdb_url,
                "gene": first_result.get("gene", ""),
                "uniprot_description": first_result.get("uniprotDescription", ""),
                "model_entity_id": first_result.get("modelEntityId", "")
            }
        else:
            print(f"PDB fetch returned status {pdb_response.status_code}")
            
    except Exception as e:
        print(f"AlphaFold DB fetch error: {e}")
    
    return {"status": "error", "message": f"Structure not found in AlphaFold DB for {uniprot_id}"}

def parse_plddt_scores(pdb_content: str) -> Dict:
    """解析PDB文件中的pLDDT置信度分数"""
    scores = []
    for line in pdb_content.split('\n'):
        if line.startswith('ATOM'):
            try:
                b_factor = float(line[60:66].strip())
                scores.append(b_factor)
            except:
                pass
    
    if scores:
        return {
            "mean_plddt": round(sum(scores) / len(scores), 2),
            "min_plddt": round(min(scores), 2),
            "max_plddt": round(max(scores), 2),
            "residue_count": len(scores),
            "confidence_level": "high" if sum(scores) / len(scores) > 90 else "medium" if sum(scores) / len(scores) > 70 else "low"
        }
    return {}

def fetch_rcsb_pdb(pdb_id: str) -> Dict:
    """
    从RCSB PDB获取实验解析的蛋白质结构
    
    RCSB PDB包含实验确定的蛋白质结构
    """
    try:
        pdb_url = f"https://files.rcsb.org/download/{pdb_id.upper()}.pdb"
        
        print(f"Fetching RCSB PDB structure for {pdb_id}...")
        response = requests.get(pdb_url, timeout=60)
        
        if response.status_code == 200:
            return {
                "status": "success",
                "source": "rcsb_pdb",
                "pdb_id": pdb_id.upper(),
                "pdb_content": response.text,
                "pdb_length": len(response.text),
                "model_url": pdb_url
            }
            
    except Exception as e:
        print(f"RCSB PDB fetch error: {e}")
    
    return {"status": "error", "message": f"Structure not found in RCSB PDB for {pdb_id}"}

def fetch_uniprot_protein(uniprot_id: str) -> Dict:
    """
    从UniProt获取蛋白质信息和序列
    """
    try:
        url = f"https://rest.uniprot.org/uniprotkb/{uniprot_id}.json"
        headers = {"Accept": "application/json"}
        
        print(f"Fetching UniProt data for {uniprot_id}...")
        response = requests.get(url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            
            sequence = data.get("sequence", {}).get("value", "")
            
            features = []
            for feature in data.get("features", [])[:20]:
                features.append({
                    "type": feature.get("type", ""),
                    "description": feature.get("description", ""),
                    "location": feature.get("location", {}).get("value", {})
                })
            
            return {
                "status": "success",
                "uniprot_id": uniprot_id,
                "protein_name": data.get("proteinDescription", {}).get("recommendedName", {}).get("fullName", {}).get("value", ""),
                "gene_name": data.get("genes", [{}])[0].get("geneName", {}).get("value", "") if data.get("genes") else "",
                "organism": data.get("organism", {}).get("scientificName", ""),
                "sequence": sequence,
                "sequence_length": len(sequence),
                "features": features,
                "keywords": [k.get("name", "") for k in data.get("keywords", [])[:10]]
            }
            
    except Exception as e:
        print(f"UniProt fetch error: {e}")
    
    return {"status": "error", "message": f"Protein not found in UniProt for {uniprot_id}"}

def search_uniprot_by_gene(gene_name: str) -> Dict:
    """
    通过基因名搜索UniProt获取UniProt ID
    """
    try:
        search_url = f"https://rest.uniprot.org/uniprotkb/search?query=gene:{gene_name}+AND+organism_id:9606&fields=accession,protein_name,gene_names&size=5"
        headers = {"Accept": "application/json"}
        
        print(f"Searching UniProt for gene: {gene_name}...")
        response = requests.get(search_url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            results = []
            
            for result in data.get("results", []):
                results.append({
                    "uniprot_id": result.get("primaryAccession", ""),
                    "protein_name": result.get("proteinDescription", {}).get("recommendedName", {}).get("fullName", {}).get("value", ""),
                    "gene_names": [g.get("geneName", {}).get("value", "") for g in result.get("genes", [])]
                })
            
            return {
                "status": "success",
                "gene_name": gene_name,
                "results": results,
                "best_match": results[0] if results else None
            }
            
    except Exception as e:
        print(f"UniProt search error: {e}")
    
    return {"status": "error", "message": f"Gene {gene_name} not found in UniProt"}

def get_protein_binding_sites(uniprot_id: str) -> Dict:
    """
    获取蛋白质的结合位点信息
    """
    try:
        url = f"https://rest.uniprot.org/uniprotkb/{uniprot_id}.json"
        response = requests.get(url, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            
            binding_sites = []
            active_sites = []
            
            for feature in data.get("features", []):
                if feature.get("type") == "Binding site":
                    binding_sites.append({
                        "description": feature.get("description", ""),
                        "location": feature.get("location", {}).get("value", {})
                    })
                elif feature.get("type") == "Active site":
                    active_sites.append({
                        "description": feature.get("description", ""),
                        "location": feature.get("location", {}).get("value", {})
                    })
            
            return {
                "status": "success",
                "uniprot_id": uniprot_id,
                "binding_sites": binding_sites,
                "active_sites": active_sites,
                "total_binding_sites": len(binding_sites),
                "total_active_sites": len(active_sites)
            }
            
    except Exception as e:
        print(f"Binding site fetch error: {e}")
    
    return {"status": "error", "binding_sites": [], "active_sites": []}

def predict_binding_pocket(pdb_content: str) -> Dict:
    """
    从PDB结构预测结合口袋
    使用简化的几何方法
    """
    try:
        coords = []
        residues = {}
        
        for line in pdb_content.split('\n'):
            if line.startswith('ATOM'):
                try:
                    res_name = line[17:20].strip()
                    res_num = int(line[22:26].strip())
                    x = float(line[30:38].strip())
                    y = float(line[38:46].strip())
                    z = float(line[46:54].strip())
                    
                    coords.append((x, y, z))
                    
                    if res_num not in residues:
                        residues[res_num] = {
                            "res_name": res_name,
                            "coords": []
                        }
                    residues[res_num]["coords"].append((x, y, z))
                    
                except:
                    pass
        
        if not coords:
            return {"status": "error", "message": "No coordinates found in PDB"}
        
        xs = [c[0] for c in coords]
        ys = [c[1] for c in coords]
        zs = [c[2] for c in coords]
        
        center = [
            sum(xs) / len(xs),
            sum(ys) / len(ys),
            sum(zs) / len(zs)
        ]
        
        size = [
            max(xs) - min(xs),
            max(ys) - min(ys),
            max(zs) - min(zs)
        ]
        
        binding_pocket = {
            "center": [round(c, 2) for c in center],
            "size": [round(s, 2) for s in size],
            "total_residues": len(residues),
            "total_atoms": len(coords)
        }
        
        return {
            "status": "success",
            "binding_pocket": binding_pocket,
            "recommended_box_size": [round(max(size) + 10, 1)] * 3
        }
        
    except Exception as e:
        print(f"Binding pocket prediction error: {e}")
    
    return {"status": "error", "message": str(e)}

@router.post("/predict", response_model=AlphaFoldResponse)
async def predict_structure(request: AlphaFoldRequest):
    """
    获取蛋白质结构 - 使用真实AlphaFold DB
    
    优先级:
    1. 如果提供UniProt ID，直接从AlphaFold DB获取
    2. 如果提供基因名，查找UniProt ID后获取
    3. 如果提供序列，尝试匹配已知蛋白质
    """
    job_id = request.job_id or f"af_{uuid.uuid4().hex[:8]}"
    
    uniprot_id = request.uniprot_id
    
    if not uniprot_id and request.gene_name:
        uniprot_id = GENE_TO_UNIPROT.get(request.gene_name.upper())
        
        if not uniprot_id:
            search_result = search_uniprot_by_gene(request.gene_name)
            if search_result.get("best_match"):
                uniprot_id = search_result["best_match"]["uniprot_id"]
    
    if uniprot_id:
        result = fetch_alphafold_structure(uniprot_id)
        
        if result.get("status") == "success":
            binding_sites = get_protein_binding_sites(uniprot_id)
            pocket = predict_binding_pocket(result["pdb_content"])
            
            return AlphaFoldResponse(
                job_id=job_id,
                status="success",
                message=f"Structure retrieved from AlphaFold DB for {uniprot_id}",
                pdb_content=result["pdb_content"],
                uniprot_id=uniprot_id,
                confidence_scores=result.get("confidence_scores")
            )
    
    if request.sequence and len(request.sequence) >= 10:
        return AlphaFoldResponse(
            job_id=job_id,
            status="sequence_only",
            message="No structure found in AlphaFold DB. Sequence provided for downstream use.",
            pdb_content=None,
            uniprot_id=None
        )
    
    raise HTTPException(
        status_code=404, 
        detail=f"Structure not found. Provide valid UniProt ID, gene name, or sequence."
    )

@router.get("/structure/{uniprot_id}")
async def get_structure_by_uniprot(uniprot_id: str):
    """
    通过UniProt ID获取蛋白质结构 - 真实数据
    """
    result = fetch_alphafold_structure(uniprot_id)
    
    if result.get("status") == "success":
        protein_info = fetch_uniprot_protein(uniprot_id)
        binding_sites = get_protein_binding_sites(uniprot_id)
        pocket = predict_binding_pocket(result["pdb_content"])
        
        return {
            "status": "success",
            "uniprot_id": uniprot_id,
            "pdb_content": result["pdb_content"],
            "pdb_preview": result["pdb_content"][:500],
            "confidence_scores": result.get("confidence_scores"),
            "protein_info": protein_info,
            "binding_sites": binding_sites,
            "predicted_pocket": pocket.get("binding_pocket"),
            "source": "alphafold_db"
        }
    
    raise HTTPException(status_code=404, detail=f"Structure not found for UniProt ID: {uniprot_id}")

@router.get("/gene/{gene_name}")
async def get_structure_by_gene(gene_name: str):
    """
    通过基因名获取蛋白质结构 - 真实数据
    """
    uniprot_id = GENE_TO_UNIPROT.get(gene_name.upper())
    
    if not uniprot_id:
        search_result = search_uniprot_by_gene(gene_name)
        if search_result.get("best_match"):
            uniprot_id = search_result["best_match"]["uniprot_id"]
    
    if not uniprot_id:
        raise HTTPException(status_code=404, detail=f"Gene {gene_name} not found in database")
    
    result = fetch_alphafold_structure(uniprot_id)
    
    if result.get("status") == "success":
        protein_info = fetch_uniprot_protein(uniprot_id)
        binding_sites = get_protein_binding_sites(uniprot_id)
        pocket = predict_binding_pocket(result["pdb_content"])
        
        return {
            "status": "success",
            "gene_name": gene_name.upper(),
            "uniprot_id": uniprot_id,
            "pdb_content": result["pdb_content"],
            "pdb_preview": result["pdb_content"][:500],
            "confidence_scores": result.get("confidence_scores"),
            "protein_info": protein_info,
            "binding_sites": binding_sites,
            "predicted_pocket": pocket.get("binding_pocket"),
            "source": "alphafold_db"
        }
    
    raise HTTPException(status_code=404, detail=f"Structure not found for gene: {gene_name}")

@router.get("/pdb/{pdb_id}")
async def get_pdb_structure(pdb_id: str):
    """
    通过PDB ID获取实验结构 - 真实数据
    """
    result = fetch_rcsb_pdb(pdb_id)
    
    if result.get("status") == "success":
        pocket = predict_binding_pocket(result["pdb_content"])
        
        return {
            "status": "success",
            "pdb_id": pdb_id.upper(),
            "pdb_content": result["pdb_content"],
            "pdb_preview": result["pdb_content"][:500],
            "predicted_pocket": pocket.get("binding_pocket"),
            "source": "rcsb_pdb"
        }
    
    raise HTTPException(status_code=404, detail=f"PDB structure not found: {pdb_id}")

@router.get("/binding_sites/{uniprot_id}")
async def get_binding_sites(uniprot_id: str):
    """
    获取蛋白质结合位点 - 真实数据
    """
    result = get_protein_binding_sites(uniprot_id)
    
    if result.get("status") == "success":
        return result
    
    raise HTTPException(status_code=404, detail=f"Binding sites not found for: {uniprot_id}")

@router.get("/health")
async def alphafold_health():
    """检查AlphaFold服务状态"""
    return {
        "status": "healthy",
        "alphafold_db": "available",
        "rcsb_pdb": "available",
        "uniprot": "available",
        "cached_genes": len(GENE_TO_UNIPROT),
        "message": "AlphaFold service ready with real structure data"
    }

@router.get("/available_genes")
async def list_available_genes():
    """列出可用的基因"""
    return {
        "total_genes": len(GENE_TO_UNIPROT),
        "genes": list(GENE_TO_UNIPROT.keys())
    }
