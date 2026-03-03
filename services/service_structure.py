"""
蛋白质结构获取服务
支持从RCSB PDB和AlphaFold Server获取蛋白质结构
"""

import requests
import os
from typing import Optional, Dict, List
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/structure", tags=["Structure"])

class ProteinRequest(BaseModel):
    protein_id: Optional[str] = None  # PDB ID (如 "1ABC")
    uniprot_id: Optional[str] = None  # UniProt ID (如 "P00533")
    sequence: Optional[str] = None  # 氨基酸序列
    gene_name: Optional[str] = None  # 基因名称

class StructureResponse(BaseModel):
    status: str
    protein_id: Optional[str] = None
    pdb_content: Optional[str] = None
    message: str
    source: str  # "rcsb_pdb", "alphafold", "cache"

def get_protein_from_rcsb(pdb_id: str) -> Dict:
    """从RCSB PDB获取蛋白质结构"""
    pdb_id = pdb_id.upper()
    url = f"https://files.rcsb.org/download/{pdb_id}.pdb"
    
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            return {
                "status": "success",
                "pdb_content": response.text,
                "source": "rcsb_pdb"
            }
        else:
            return {
                "status": "error",
                "message": f"PDB not found: {pdb_id}"
            }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

def get_protein_from_alphafold(uniprot_id: str) -> Dict:
    """从AlphaFold获取蛋白质结构"""
    uniprot_id = uniprot_id.upper()
    url = f"https://alphafold.ebi.ac.uk/files/AF-{uniprot_id}-F1-model_v4.pdb"
    
    try:
        response = requests.get(url, timeout=60)
        if response.status_code == 200:
            return {
                "status": "success",
                "pdb_content": response.text,
                "source": "alphafold"
            }
        else:
            return {
                "status": "error",
                "message": f"AlphaFold structure not found for {uniprot_id}"
            }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

def search_uniprot_by_gene(gene_name: str) -> Optional[str]:
    """通过基因名搜索UniProt ID"""
    url = f"https://rest.uniprot.org/uniprotkb/search?query=gene:{gene_name}+AND+organism_id:9606&fields=accession&size=1"
    
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            data = response.json()
            if data.get("results"):
                return data["results"][0]["accession"]
    except:
        pass
    return None

@router.post("/get_structure", response_model=StructureResponse)
async def get_protein_structure(request: ProteinRequest):
    """
    获取蛋白质3D结构
    
    支持三种输入方式:
    1. PDB ID - 直接从RCSB PDB获取
    2. UniProt ID - 从AlphaFold获取
    3. 基因名称 - 自动搜索后从AlphaFold获取
    """
    # 方式1: PDB ID
    if request.protein_id:
        result = get_protein_from_rcsb(request.protein_id)
        if result["status"] == "success":
            return StructureResponse(
                status="success",
                protein_id=request.protein_id,
                pdb_content=result["pdb_content"],
                message=f"Structure retrieved from RCSB PDB: {request.protein_id}",
                source=result["source"]
            )
    
    # 方式2: UniProt ID
    uniprot_id = request.uniprot_id
    if not uniprot_id and request.gene_name:
        uniprot_id = search_uniprot_by_gene(request.gene_name)
    
    if uniprot_id:
        result = get_protein_from_alphafold(uniprot_id)
        if result["status"] == "success":
            return StructureResponse(
                status="success",
                protein_id=uniprot_id,
                pdb_content=result["pdb_content"],
                message=f"Structure retrieved from AlphaFold: {uniprot_id}",
                source=result["source"]
            )
        else:
            return StructureResponse(
                status="error",
                message=f"Could not get structure: {result.get('message', 'Unknown error')}",
                source="error"
            )
    
    # 方式3: 氨基酸序列 - 暂不支持本地预测
    if request.sequence:
        return StructureResponse(
            status="error",
            message="Sequence-based prediction requires AlphaFold server. Please provide PDB ID or UniProt ID.",
            source="error"
        )
    
    raise HTTPException(
        status_code=400, 
        detail="Please provide one of: protein_id, uniprot_id, or gene_name"
    )

@router.get("/pdb/{pdb_id}")
async def get_pdb_structure(pdb_id: str):
    """通过PDB ID获取结构"""
    result = get_protein_from_rcsb(pdb_id)
    if result["status"] == "success":
        return {
            "status": "success",
            "pdb_content": result["pdb_content"],
            "source": result["source"]
        }
    raise HTTPException(status_code=404, detail=result.get("message", "PDB not found"))

@router.get("/alphafold/{uniprot_id}")
async def get_alphafold_structure(uniprot_id: str):
    """通过UniProt ID获取AlphaFold结构"""
    result = get_protein_from_alphafold(uniprot_id)
    if result["status"] == "success":
        return {
            "status": "success",
            "pdb_content": result["pdb_content"],
            "source": result["source"]
        }
    raise HTTPException(status_code=404, detail=result.get("message", "AlphaFold structure not found"))

@router.get("/gene/{gene_name}")
async def get_structure_by_gene(gene_name: str):
    """通过基因名获取结构"""
    uniprot_id = search_uniprot_by_gene(gene_name)
    if not uniprot_id:
        raise HTTPException(status_code=404, detail=f"UniProt ID not found for gene: {gene_name}")
    
    result = get_protein_from_alphafold(uniprot_id)
    if result["status"] == "success":
        return {
            "status": "success",
            "uniprot_id": uniprot_id,
            "gene_name": gene_name,
            "pdb_content": result["pdb_content"],
            "source": result["source"]
        }
    raise HTTPException(status_code=404, detail=result.get("message", "Structure not found"))

@router.get("/health")
async def structure_health():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "structure",
        "sources": ["rcsb_pdb", "alphafold"]
    }

# 常用靶点示例数据
COMMON_TARGETS = {
    "EGFR": "P00533",
    "KRAS": "P01116", 
    "TP53": "P04637",
    "BRCA1": "P38398",
    "ALK": "Q9UMX5",
    "BRAF": "P15056",
    "MEK1": "Q02750",
    "VEGFR2": "P35968",
    "HER2": "P04626",
    "PD1": "Q15196",
    "PDL1": "Q9NZQ7"
}

@router.get("/common_targets")
async def get_common_targets():
    """获取常用药物靶点列表"""
    return {
        "targets": COMMON_TARGETS,
        "description": "Common drug targets with UniProt IDs"
    }
