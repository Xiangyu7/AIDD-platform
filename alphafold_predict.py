#!/usr/bin/env python3
"""
AlphaFold 3 本地推理服务
根据氨基酸序列预测蛋白质3D结构
"""

import json
import os
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Optional, Dict
import numpy as np

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

def predict_structure(sequence: str, job_id: str = None) -> Dict:
    """
    使用AlphaFold 3预测蛋白质结构
    
    Args:
        sequence: 氨基酸序列
        job_id: 任务ID
        
    Returns:
        包含PDB内容和结果的字典
    """
    if not job_id:
        job_id = str(uuid.uuid4())[:8]
    
    try:
        from alphafold3 import ImperialAlphaFold3
        from alphafold3 import inputs
        from alphafold3 import model_modules
        import haiku as hk
        
        job_id = f"af3_{job_id}"
        
        with tempfile.TemporaryDirectory() as tmpdir:
            input_file = Path(tmpdir) / f"{job_id}.json"
            output_dir = Path(tmpdir) / "output"
            output_dir.mkdir(parents=True, exist_ok=True)
            
            input_data = {
                "name": job_id,
                "sequences": [
                    {
                        "protein": {
                            "id": ["A"],
                            "sequence": sequence
                        }
                    }
                ]
            }
            
            with open(input_file, 'w') as f:
                json.dump(input_data, f)
            
            try:
                af3 = ImperialAlphaFold3()
                results = af3.predict(
                    input_path=str(input_file),
                    output_dir=str(output_dir)
                )
                
                pdb_file = output_dir / f"{job_id}.pdb"
                if pdb_file.exists():
                    with open(pdb_file, 'r') as f:
                        pdb_content = f.read()
                    
                    return {
                        "status": "success",
                        "job_id": job_id,
                        "pdb_content": pdb_content,
                        "sequence_length": len(sequence),
                        "message": "Structure predicted successfully"
                    }
                else:
                    return {
                        "status": "error",
                        "job_id": job_id,
                        "message": "Output PDB file not generated"
                    }
                    
            except Exception as e:
                return {
                    "status": "error",
                    "job_id": job_id,
                    "message": f"Prediction failed: {str(e)}"
                }
                
    except ImportError as e:
        return {
            "status": "error",
            "message": f"AlphaFold 3 not properly installed: {str(e)}"
        }
    except Exception as e:
        return {
            "status": "error", 
            "message": f"Unexpected error: {str(e)}"
        }


def predict_with_genes(genes: list, sequences: Dict[str, str]) -> Dict:
    """
    根据基因名和序列进行批量预测
    """
    results = []
    for gene in genes:
        sequence = sequences.get(gene, "")
        if not sequence:
            results.append({
                "gene": gene,
                "status": "error",
                "message": "Sequence not provided"
            })
            continue
            
        result = predict_structure(sequence, gene)
        result["gene"] = gene
        results.append(result)
    
    return {
        "total": len(genes),
        "results": results
    }


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="AlphaFold 3 prediction")
    parser.add_argument("--sequence", "-s", type=str, help="Amino acid sequence")
    parser.add_argument("--gene", "-g", type=str, help="Gene name")
    parser.add_argument("--uniprot", "-u", type=str, help="UniProt ID")
    parser.add_argument("--output", "-o", type=str, help="Output PDB file")
    
    args = parser.parse_args()
    
    if args.sequence:
        result = predict_structure(args.sequence)
        print(json.dumps(result, indent=2))
        
        if args.output and result.get("status") == "success":
            with open(args.output, 'w') as f:
                f.write(result["pdb_content"])
            print(f"Saved to {args.output}")
    else:
        parser.print_help()
