"""
精准医疗流程服务 - 核心逻辑
患者突变基因 → 突变蛋白结构预测 → 结构差异分析 → 针对性药物设计
"""

import os
import sys
import uuid
import time
import asyncio
import tempfile
import threading
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, BackgroundTasks

router = APIRouter(prefix="/precision_medicine", tags=["PrecisionMedicine"])
PRECISION_JOBS = {}

try:
    from services.service_alphafold_local import run_alphafold3_from_sequence
    ALPHAFOLD_LOCAL_AVAILABLE = True
except:
    ALPHAFOLD_LOCAL_AVAILABLE = False

try:
    from services.service_alphafold import fetch_alphafold_structure, GENE_TO_UNIPROT
    ALPHAFOLD_DB_AVAILABLE = True
except:
    ALPHAFOLD_DB_AVAILABLE = False

try:
    from admet_predictor import ADMETPredictor
    admet_predictor = ADMETPredictor()
    ADMET_AVAILABLE = True
except:
    ADMET_AVAILABLE = False

try:
    from diffusion_generator import DiffusionMoleculeGenerator
    diffusion_model = DiffusionMoleculeGenerator()
    DIFFUSION_AVAILABLE = True
except:
    DIFFUSION_AVAILABLE = False
    diffusion_model = None

try:
    from smiles_generator import SMILESGeneratorWrapper
    smiles_generator = SMILESGeneratorWrapper()
    SMILES_GENERATOR_AVAILABLE = True
except:
    SMILES_GENERATOR_AVAILABLE = False
    smiles_generator = None

try:
    from services.service_schrodinger import run_glide_docking, check_schrodinger_available
    schrodinger_status = check_schrodinger_available()
    SCHRODINGER_AVAILABLE = schrodinger_status.get("glide", False)
    print(f"Schrodinger Glide available: {SCHRODINGER_AVAILABLE}")
except Exception as e:
    SCHRODINGER_AVAILABLE = False
    print(f"Schrodinger not available: {e}")

try:
    from vina_predictor import VINAPredictor
    vina_predictor = VINAPredictor()
    VINA_AVAILABLE = True
    print(f"VINA available: True")
except Exception as e:
    VINA_AVAILABLE = False
    vina_predictor = None
    print(f"VINA not available: {e}")

SEED_DRUGS = {
    "EGFR": {
        "Osimertinib": "COc1cc(N(C)CCN(C)C)c(Nc2nccc(-c3cn(C)c4ccccc34)n2)cc1O",
        "Gefitinib": "COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1",
        "Erlotinib": "COc1cc2ncnc(Nc3ccc(Br)cc3)c2cc1OCCOC",
        "Afatinib": "CN(C)C/C=C/C(=O)Nc1cc(Oc2ccc3ncnc(Nc4ccc(F)c(F)c4)c3c2)cc1NC(=O)C/C=C/C(=O)O"
    },
    "KRAS": {
        "Sotorasib": "Cc1ccc(-c2nc(N3CCN(C(=O)c4ccco4)CC3)c(-c3cnc(C)cc3)s2)cc1",
        "Adagrasib": "Cc1ccc(-c2nc(N3CCN(C(=O)c4ccc(F)cc4)CC3)c(-c3cnc(C)cc3)s2)cc1C"
    },
    "TP53": {},
    "ALK": {
        "Alectinib": "Cc1ccc(C)c(Nc2ncnc3ccc(-c4ccncc4)cc23)c1C",
        "Crizotinib": "Cc1ccc(C)c(Nc2ncnc3cc(OC)c(OC)cc23)c1"
    },
    "BRAF": {
        "Vemurafenib": "Cc1ccc(F)c(C(=O)Nc2ccc(S(=O)(=O)NC(=O)Nc3ccc(Cl)cc3)cc2)c1",
        "Dabrafenib": "Cc1ccc(F)c(C(=O)Nc2ccc(S(=O)(=O)NC(=O)Nc3ccc(F)c(C(F)(F)F)c3)cc2)c1"
    }
}

GENE_SEQUENCES = {
    "EGFR": {"uniprot_id": "P00533", "sequence": "MRPSGTAGAALLALLAALCPASRALEEKKVCQGTSNKLTQLGTFEDHFLSLQRMFNNCEVVLGNLEITYVQRNYDLSFLKTIQEVAGYVLIALNTVERIPLENLQIIRGNMYYENSYALAVLSNYDANKTGLKELPMRNLQEILHGAVRFSNNPALCNVESIQWRDIVSSDFLSNMSMDFQNHLGSCQKCDPSCPNGSCWGAGEENCQKLTKIICAQQCSGRCRGKSPSDCCHNQCAAGCTGPRESDCLVCRKFRDEATCKDTCPPLMLYNPTTYQMDVNPEGKYSFGATCVKKCPRNYVVTDHGSCVRACGADSYEMEEDGVRKCKKCEGPCRKVCNGIGIGEFKDSLSINATNIKHFKNCTSISGDLHILPVAFRGDSFTHTPPLDPQELDILKTVKEITGFLLIQAWPENRTDLHAFENLEIIRGRTKQHGQFSLAVVSLNITSLGLRSLKEISDGDVIISGNKNLCYANTINWKKLFGTSGQKTKIISNRGENSCKATGQVCHALCSPEGKWGEPSTQ"},
    "KRAS": {"uniprot_id": "P01116", "sequence": "MTEYKLVVVGAGGVGKSALTIQLIQNHFVDEYDPTIEDSYRKQVVIDGETCLLDILDTAGQEEYSAMRDQYMRTGEGFLCVFAINNTKSFEDIHHYREQIKRVKDSEDVPMVLVGNKCDLPARTVETRQAQDLARSYGIPYIETSAKTRQGVEDAFYTLVREIRQHKLRKLNPPDESGPG"},
    "TP53": {"uniprot_id": "P04637", "sequence": "MEEPQSDPSVEPPLSQETFSDLWKLLPENNVLSPLPSQAMDDLMLSPDDIEQWFTEDPGPDEAPRMPEAAPPVAPAPAAPTPAAPAPAPSWPLSSSVPSQKTYQGSYGFRLGFLHSGTAKSVTCTYSPALNKMFCQLAKTCPVQLWVDSTPPPGTRVRAMAIYKQSQHMTEVVRRCPHHERCSDSDGLAPPQHLIRVEGNLRVEYLDDRNTFRHSVVVPYEPPEVGSDCTTIHYNYMCNSSCMGGMNRRPILTIITLEDSSGNLLGRNSFEVRVCACPGRDRRTEEENLRKKGEPHHELPPGSTKRALPNNTSSSPQPKKKPLDGEYFTLQIRGRERFEMFRELNEALELKDAQAGKEPGGSRAHSSHLKSKKGQSTSRHKKLMFKTEGPDSD"}
}

KNOWN_MUTATIONS = {
    "EGFR": [
        {"name": "L858R", "position": 858, "wild_type": "L", "mutant": "R", "description": "最常见激活突变，对一代TKI敏感"},
        {"name": "T790M", "position": 790, "wild_type": "T", "mutant": "M", "description": "耐药突变，需要三代TKI"},
        {"name": "C797S", "position": 797, "wild_type": "C", "mutant": "S", "description": "三代TKI耐药突变"},
        {"name": "Exon19del", "position": 746, "wild_type": "L", "mutant": "del", "description": "外显子19缺失，对TKI敏感"}
    ],
    "KRAS": [
        {"name": "G12C", "position": 12, "wild_type": "G", "mutant": "C", "description": "可被Sotorasib靶向"},
        {"name": "G12D", "position": 12, "wild_type": "G", "mutant": "D", "description": "常见突变，预后较差"},
        {"name": "G12V", "position": 12, "wild_type": "G", "mutant": "V", "description": "激活突变"}
    ]
}

APPROVED_DRUGS = {
    "EGFR": {
        "wild_type": [],
        "L858R": ["Gefitinib", "Erlotinib", "Afatinib"],
        "T790M": ["Osimertinib", "Rociletinib"],
        "C797S": ["Amivantamab", "Patritumab deruxtecan"],
        "Exon19del": ["Gefitinib", "Erlotinib", "Osimertinib"]
    },
    "KRAS": {
        "wild_type": [],
        "G12C": ["Sotorasib", "Adagrasib"],
        "G12D": ["MRTX1133 (临床中)"],
        "G12V": ["临床试验中"]
    }
}

class MutationInfo(BaseModel):
    position: int
    wild_type: str
    mutant: str

class DesignParams(BaseModel):
    min_qed: float = 0.5
    max_toxicity: float = 0.3
    min_solubility: float = -5
    min_logp: float = 0
    max_logp: float = 5
    min_mw: float = 200
    max_mw: float = 600
    max_binding_energy: float = -7
    check_pains: bool = True
    check_toxicophores: bool = True
    check_herg: bool = True
    max_iterations: int = 5

class PrecisionRequest(BaseModel):
    gene_name: str
    dna_sequence: Optional[str] = None
    protein_sequence: Optional[str] = None
    mutations: Optional[List[MutationInfo]] = None
    num_candidates: int = 10
    design_params: Optional[DesignParams] = None

def apply_mutation_to_sequence(sequence: str, position: int, wild_type: str, mutant: str) -> str:
    """将突变应用到蛋白质序列"""
    if position < 1 or position > len(sequence):
        return sequence
    
    seq_list = list(sequence)
    if seq_list[position - 1] == wild_type:
        if mutant == "del":
            seq_list.pop(position - 1)
        else:
            seq_list[position - 1] = mutant
    return "".join(seq_list)

def analyze_mutation_impact(wt_structure: Dict, mt_structure: Dict, mutation: Dict) -> Dict:
    """分析突变对蛋白质结构的影响"""
    impact = {
        "mutation": mutation.get("name", f"{mutation.get('wild_type')}{mutation.get('position')}{mutation.get('mutant')}"),
        "structural_changes": [],
        "binding_site_impact": "unknown",
        "stability_change": "unknown",
        "drug_resistance_risk": "low"
    }
    
    wt_aa = mutation.get("wild_type", "")
    mt_aa = mutation.get("mutant", "")
    position = mutation.get("position", 0)
    
    AA_PROPERTIES = {
        'A': {'size': 'small', 'charge': 'neutral', 'polarity': 'nonpolar', 'hydropathy': 1.8},
        'R': {'size': 'large', 'charge': 'positive', 'polarity': 'polar', 'hydropathy': -4.5},
        'N': {'size': 'small', 'charge': 'neutral', 'polarity': 'polar', 'hydropathy': -3.5},
        'D': {'size': 'small', 'charge': 'negative', 'polarity': 'polar', 'hydropathy': -3.5},
        'C': {'size': 'small', 'charge': 'neutral', 'polarity': 'polar', 'hydropathy': 2.5},
        'E': {'size': 'medium', 'charge': 'negative', 'polarity': 'polar', 'hydropathy': -3.5},
        'Q': {'size': 'medium', 'charge': 'neutral', 'polarity': 'polar', 'hydropathy': -3.5},
        'G': {'size': 'tiny', 'charge': 'neutral', 'polarity': 'nonpolar', 'hydropathy': -0.4},
        'H': {'size': 'medium', 'charge': 'positive', 'polarity': 'polar', 'hydropathy': -3.2},
        'I': {'size': 'large', 'charge': 'neutral', 'polarity': 'nonpolar', 'hydropathy': 4.5},
        'L': {'size': 'large', 'charge': 'neutral', 'polarity': 'nonpolar', 'hydropathy': 3.8},
        'K': {'size': 'large', 'charge': 'positive', 'polarity': 'polar', 'hydropathy': -3.9},
        'M': {'size': 'large', 'charge': 'neutral', 'polarity': 'nonpolar', 'hydropathy': 1.9},
        'F': {'size': 'large', 'charge': 'neutral', 'polarity': 'nonpolar', 'hydropathy': 2.8},
        'P': {'size': 'medium', 'charge': 'neutral', 'polarity': 'nonpolar', 'hydropathy': -1.6},
        'S': {'size': 'small', 'charge': 'neutral', 'polarity': 'polar', 'hydropathy': -0.8},
        'T': {'size': 'small', 'charge': 'neutral', 'polarity': 'polar', 'hydropathy': -0.7},
        'W': {'size': 'large', 'charge': 'neutral', 'polarity': 'nonpolar', 'hydropathy': -0.9},
        'Y': {'size': 'large', 'charge': 'neutral', 'polarity': 'polar', 'hydropathy': -1.3},
        'V': {'size': 'medium', 'charge': 'neutral', 'polarity': 'nonpolar', 'hydropathy': 4.2}
    }
    
    wt_conf = wt_structure.get("confidence_scores", {})
    mt_conf = mt_structure.get("confidence_scores", {})
    
    if wt_conf.get("mean_plddt") and mt_conf.get("mean_plddt"):
        conf_diff = mt_conf["mean_plddt"] - wt_conf["mean_plddt"]
        if conf_diff < -10:
            impact["stability_change"] = "decreased"
            impact["structural_changes"].append(f"置信度下降{abs(conf_diff):.1f}，结构稳定性可能降低")
        elif conf_diff > 10:
            impact["stability_change"] = "increased"
            impact["structural_changes"].append(f"置信度上升{conf_diff:.1f}")
        else:
            impact["stability_change"] = "minimal"
    elif wt_aa and mt_aa and wt_aa in AA_PROPERTIES and mt_aa in AA_PROPERTIES:
        wt_prop = AA_PROPERTIES[wt_aa]
        mt_prop = AA_PROPERTIES[mt_aa]
        
        hydropathy_diff = abs(wt_prop['hydropathy'] - mt_prop['hydropathy'])
        if hydropathy_diff > 3:
            impact["stability_change"] = "likely_decreased"
            impact["structural_changes"].append(
                f"氨基酸性质显著变化: {wt_aa}(疏水性{wt_prop['hydropathy']:.1f}) → {mt_aa}(疏水性{mt_prop['hydropathy']:.1f})"
            )
        elif hydropathy_diff > 1.5:
            impact["stability_change"] = "moderate"
            impact["structural_changes"].append(
                f"氨基酸性质中度变化: {wt_aa}({wt_prop['size']},{wt_prop['charge']}) → {mt_aa}({mt_prop['size']},{mt_prop['charge']})"
            )
        else:
            impact["stability_change"] = "minimal"
            impact["structural_changes"].append(
                f"氨基酸性质相似: {wt_aa} → {mt_aa}"
            )
        
        if wt_prop['charge'] != mt_prop['charge']:
            impact["structural_changes"].append(
                f"电荷变化: {wt_prop['charge']} → {mt_prop['charge']}，可能影响静电相互作用"
            )
        
        if wt_prop['size'] != mt_prop['size']:
            impact["structural_changes"].append(
                f"体积变化: {wt_prop['size']} → {mt_prop['size']}，可能影响空间位阻"
            )
    
    BINDING_SITE_REGIONS = {
        "EGFR": [(718, 750), (790, 800), (855, 870), (973, 990)],
        "KRAS": [(10, 20), (60, 70), (116, 130)],
        "TP53": [(235, 250), (270, 290)],
        "ALK": [(1190, 1210), (1250, 1270)],
        "BRAF": [(594, 610), (630, 650)]
    }
    
    gene = mutation.get("gene", "EGFR") if isinstance(mutation, dict) else "EGFR"
    binding_sites = BINDING_SITE_REGIONS.get(gene, [])
    
    for start, end in binding_sites:
        if start <= position <= end:
            impact["binding_site_impact"] = "potentially_altered"
            impact["structural_changes"].append(f"突变位置{position}位于功能关键区域({start}-{end})")
            
            if mt_aa in ['R', 'K', 'H']:
                impact["binding_site_impact"] = "likely_altered"
                impact["structural_changes"].append("引入带正电残基，可能影响药物结合")
            elif wt_aa in ['R', 'K', 'H'] and mt_aa not in ['R', 'K', 'H']:
                impact["binding_site_impact"] = "likely_altered"
                impact["structural_changes"].append("移除带正电残基，可能影响药物结合")
            break
    
    if mutation.get("name") in ["T790M", "C797S", "L858R"]:
        impact["drug_resistance_risk"] = "high"
        impact["binding_site_impact"] = "altered"
        if mutation.get("name") == "T790M":
            impact["structural_changes"].append("T790M: 门控突变，导致一代TKI耐药")
        elif mutation.get("name") == "C797S":
            impact["structural_changes"].append("C797S: 共价结合位点突变，导致三代TKI耐药")
        elif mutation.get("name") == "L858R":
            impact["structural_changes"].append("L858R: 激活突变，增加激酶活性")
    elif impact["binding_site_impact"] in ["altered", "likely_altered"]:
        impact["drug_resistance_risk"] = "moderate"
    
    if impact["stability_change"] == "unknown":
        impact["stability_change"] = "insufficient_data"
    if impact["binding_site_impact"] == "unknown":
        impact["binding_site_impact"] = "outside_known_regions"
    
    return impact

def recommend_drugs(gene: str, mutation_name: str) -> List[Dict]:
    """根据基因和突变推荐药物 - 三级逻辑"""
    drugs = APPROVED_DRUGS.get(gene, {}).get(mutation_name, [])
    return [{"name": d, "status": "approved" if "临床" not in d else "clinical"} for d in drugs]

def has_seed_drugs(gene: str) -> bool:
    """检查该基因是否有种子药物"""
    return len(SEED_DRUGS.get(gene.upper(), {})) > 0

def generate_drugs_from_seed(gene: str, num_candidates: int = 10, design_params: DesignParams = None) -> List[Dict]:
    """基于种子药物生成新分子，支持迭代优化"""
    candidates = []
    gene_seeds = SEED_DRUGS.get(gene.upper(), {})
    params = design_params or DesignParams()
    
    if not gene_seeds:
        return candidates
    
    passed_candidates = []
    all_candidates = []
    iteration = 0
    max_iter = params.max_iterations
    
    while len(passed_candidates) < num_candidates and iteration < max_iter:
        iteration += 1
        print(f"Generation iteration {iteration}/{max_iter}, passed: {len(passed_candidates)}/{num_candidates}")
        
        for drug_name, seed_smiles in list(gene_seeds.items())[:2]:
            try:
                if SMILES_GENERATOR_AVAILABLE and smiles_generator:
                    new_smiles_list = smiles_generator.generate(
                        num_samples=num_candidates // 2,
                        prompt=seed_smiles
                    )
                    for smiles in new_smiles_list:
                        candidate = evaluate_molecule(smiles, params)
                        if candidate:
                            candidate["source"] = f"seed:{drug_name}"
                            candidate["iteration"] = iteration
                            all_candidates.append(candidate)
                            if candidate.get("passed_filters", True):
                                passed_candidates.append(candidate)
            except Exception as e:
                print(f"SMILES generation error: {e}")
            
            try:
                if DIFFUSION_AVAILABLE and diffusion_model:
                    new_smiles_list = diffusion_model.generate(
                        num_samples=num_candidates // 2,
                        reference_smiles=seed_smiles
                    )
                    for smiles in new_smiles_list:
                        candidate = evaluate_molecule(smiles, params)
                        if candidate:
                            candidate["source"] = f"diffusion:{drug_name}"
                            candidate["iteration"] = iteration
                            all_candidates.append(candidate)
                            if candidate.get("passed_filters", True):
                                passed_candidates.append(candidate)
            except Exception as e:
                print(f"Diffusion generation error: {e}")
    
    if passed_candidates:
        return passed_candidates[:num_candidates]
    return all_candidates[:num_candidates]

def generate_drugs_de_novo(gene: str, num_candidates: int = 10, design_params: DesignParams = None) -> List[Dict]:
    """从零生成新分子（基于蛋白口袋），支持迭代优化"""
    candidates = []
    params = design_params or DesignParams()
    
    passed_candidates = []
    all_candidates = []
    iteration = 0
    max_iter = params.max_iterations
    
    while len(passed_candidates) < num_candidates and iteration < max_iter:
        iteration += 1
        print(f"De novo generation iteration {iteration}/{max_iter}")
        
        try:
            if DIFFUSION_AVAILABLE and diffusion_model:
                results = diffusion_model.generate(num_samples=num_candidates)
                for smiles in results:
                    candidate = evaluate_molecule(smiles, params)
                    if candidate:
                        candidate["source"] = "de_novo"
                        candidate["iteration"] = iteration
                        all_candidates.append(candidate)
                        if candidate.get("passed_filters", True):
                            passed_candidates.append(candidate)
        except Exception as e:
            print(f"De novo generation error: {e}")
    
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem
        
        gene_info = GENE_SEQUENCES.get(gene.upper(), {})
        uniprot_id = gene_info.get("uniprot_id")
        
        if uniprot_id and ALPHAFOLD_DB_AVAILABLE:
            structure = fetch_alphafold_structure(uniprot_id)
            if structure.get("status") == "success":
                candidates.append({
                    "smiles": "Generated based on protein pocket",
                    "source": "pocket_based",
                    "note": "Requires Schrodinger/Glide for full generation",
                    "iteration": iteration
                })
    except Exception as e:
        print(f"Pocket-based generation error: {e}")
    
    if passed_candidates:
        return passed_candidates[:num_candidates]
    return all_candidates[:num_candidates]

def evaluate_molecule(smiles: str, design_params: DesignParams = None) -> Optional[Dict]:
    """评估分子性质，支持参数约束检查"""
    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors
        from rdkit.Chem.QED import qed
        
        mol = Chem.MolFromSmiles(smiles)
        if not mol:
            return None
        
        mw = Descriptors.MolWt(mol)
        logp = Descriptors.MolLogP(mol)
        qed_score = qed(mol)
        
        params = design_params or DesignParams()
        
        if mw < params.min_mw or mw > params.max_mw:
            return None
        if logp < params.min_logp or logp > params.max_logp:
            return None
        if qed_score < params.min_qed:
            return None
        
        result = {
            "smiles": smiles,
            "mw": round(mw, 2),
            "logp": round(logp, 2),
            "qed": round(qed_score, 3),
            "status": "generated",
            "passed_filters": True,
            "filter_details": []
        }
        
        if ADMET_AVAILABLE and admet_predictor:
            try:
                admet = admet_predictor.predict(smiles)
                result["toxicity"] = admet.get("toxicity", 0)
                result["solubility"] = admet.get("solubility", 0)
                
                if result["toxicity"] > params.max_toxicity:
                    result["passed_filters"] = False
                    result["filter_details"].append(f"毒性 {result['toxicity']:.2f} > {params.max_toxicity}")
                
                if result["solubility"] < params.min_solubility:
                    result["passed_filters"] = False
                    result["filter_details"].append(f"溶解度 {result['solubility']:.2f} < {params.min_solubility}")
                
                if params.check_pains and admet.get("pains", {}).get("pains_flag"):
                    result["passed_filters"] = False
                    result["filter_details"].append("包含PAINS警报结构")
                
                if params.check_toxicophores and admet.get("toxicophores", {}).get("toxicophore_flag"):
                    result["passed_filters"] = False
                    result["filter_details"].append("包含毒性基团")
                
                if params.check_herg and admet.get("herg", {}).get("herg_risk") == "high":
                    result["passed_filters"] = False
                    result["filter_details"].append("hERG心脏毒性风险高")
            except:
                pass
        
        return result
    except Exception as e:
        return None

def run_docking_validation(smiles: str, protein_pdb: str, design_params: DesignParams = None) -> Dict:
    """使用VINA进行对接验证（优先）或薛定谔Glide"""
    params = design_params or DesignParams()
    
    result = {
        "smiles": smiles,
        "docking_performed": False,
        "docking_score": None,
        "passed_docking": True
    }
    
    if not protein_pdb:
        result["note"] = "No protein structure for docking"
        return result
    
    try:
        import tempfile
        import os
        from rdkit import Chem
        from rdkit.Chem import AllChem
        
        print(f"DEBUG run_docking_validation: Starting docking for smiles (len={len(smiles)})")
        
        mol = Chem.MolFromSmiles(smiles)
        if not mol:
            result["note"] = "Invalid SMILES"
            return result
        
        mol = Chem.AddHs(mol)
        AllChem.EmbedMolecule(mol, AllChem.ETKDGv3())
        AllChem.MMFFOptimizeMolecule(mol)
        
        ligand_path = os.path.join(tempfile.gettempdir(), f"ligand_{uuid.uuid4().hex[:8]}.sdf")
        writer = Chem.SDWriter(ligand_path)
        writer.write(mol)
        writer.close()
        
        protein_path = os.path.join(tempfile.gettempdir(), f"protein_{uuid.uuid4().hex[:8]}.pdb")
        with open(protein_path, 'w') as f:
            f.write(protein_pdb)
        
        if VINA_AVAILABLE and vina_predictor:
            print(f"DEBUG: Using VINA for docking")
            try:
                vina_result = vina_predictor.dock(
                    receptor_pdb=protein_path,
                    ligand_sdf=ligand_path,
                    center_x=0, center_y=0, center_z=0,
                    size_x=20, size_y=20, size_z=20
                )
                
                if vina_result.get("status") == "success":
                    result["docking_performed"] = True
                    result["docking_score"] = vina_result.get("best_score")
                    result["docking_tool"] = "VINA"
                    
                    if params.max_binding_energy and result["docking_score"]:
                        if result["docking_score"] > params.max_binding_energy:
                            result["passed_docking"] = False
                            result["filter_details"] = [f"结合能 {result['docking_score']:.1f} > {params.max_binding_energy}"]
                    
                    print(f"DEBUG: VINA docking success, score={result['docking_score']}")
                else:
                    result["note"] = f"VINA failed: {vina_result.get('message', 'Unknown')}"
            except Exception as e:
                result["note"] = f"VINA error: {str(e)}"
        
        elif SCHRODINGER_AVAILABLE:
            print(f"DEBUG: Using Glide for docking")
            docking_result = run_glide_docking(
                receptor_file=protein_path,
                ligand_file=ligand_path,
                output_dir=tempfile.gettempdir()
            )
            
            print(f"DEBUG: run_glide_docking returned: {docking_result}")
            
            if docking_result.get("status") == "success":
                result["docking_performed"] = True
                result["docking_score"] = docking_result.get("docking_score")
                result["docking_tool"] = "Glide"
                
                if params.max_binding_energy and result["docking_score"]:
                    if result["docking_score"] > params.max_binding_energy:
                        result["passed_docking"] = False
                        result["filter_details"] = [f"结合能 {result['docking_score']:.1f} > {params.max_binding_energy}"]
            else:
                result["note"] = docking_result.get("message", "Docking failed")
        else:
            result["note"] = "No docking tool available"
        
        try:
            os.unlink(ligand_path)
            os.unlink(protein_path)
        except:
            pass
        
    except Exception as e:
        result["error"] = str(e)
        print(f"DEBUG: Docking error: {e}")
    
    return result

GLIDE_LOCK = threading.Lock()

def dock_single_candidate(args):
    """单个候选药物的对接任务（用于并行执行，但Glide部分串行）"""
    candidate, protein_pdb, design_params, candidate_idx, total = args
    
    from services.service_schrodinger import run_glide_docking
    from rdkit import Chem
    from rdkit.Chem import AllChem
    import shutil
    
    smiles = candidate.get("smiles", "")
    print(f"DEBUG: Docking candidate {candidate_idx+1}/{total}, smiles length: {len(smiles)}")
    
    temp_dir = tempfile.mkdtemp()
    receptor_path = os.path.join(temp_dir, "receptor.pdb")
    
    with open(receptor_path, 'w') as f:
        f.write(protein_pdb)
    
    docking_result = {"docking_performed": False, "docking_score": None}
    
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol:
            mol = Chem.AddHs(mol)
            AllChem.EmbedMolecule(mol, randomSeed=42)
            AllChem.MMFFOptimizeMolecule(mol)
            ligand_path = os.path.join(temp_dir, "ligand.sdf")
            writer = Chem.SDWriter(ligand_path)
            writer.write(mol)
            writer.close()
            
            with GLIDE_LOCK:
                print(f"DEBUG: Glide lock acquired for candidate {candidate_idx+1}/{total}")
                result = run_glide_docking(
                    receptor_path,
                    ligand_path,
                    temp_dir,
                    grid_size=[20, 20, 20],
                    precision="SP"
                )
                print(f"DEBUG: Glide lock released for candidate {candidate_idx+1}/{total}")
            
            params = design_params or DesignParams()
            docking_result = {
                "smiles": smiles,
                "docking_performed": True,
                "docking_score": result.get("docking_score"),
                "passed_docking": result.get("docking_score") is not None and result.get("docking_score") <= params.max_binding_energy,
                "docking_tool": "Glide",
                "filter_details": []
            }
            
            if result.get("docking_score") is not None and result.get("docking_score") > params.max_binding_energy:
                docking_result["filter_details"] = [f"结合能 {result.get('docking_score'):.1f} > {params.max_binding_energy}"]
    except Exception as e:
        print(f"DEBUG: Docking error for candidate {candidate_idx}: {e}")
        docking_result = {"docking_performed": False, "docking_score": None, "error": str(e)}
    
    try:
        shutil.rmtree(temp_dir)
    except:
        pass
    
    return candidate_idx, candidate, docking_result, design_params


def validate_candidates_with_docking(candidates: List[Dict], protein_pdb: str, design_params: DesignParams = None) -> List[Dict]:
    """对候选分子进行并行对接验证 - 使用线程池+互斥锁确保Glide串行执行"""
    print(f"DEBUG validate_candidates_with_docking: SCHRODINGER_AVAILABLE={SCHRODINGER_AVAILABLE}, protein_pdb_len={len(protein_pdb) if protein_pdb else 0}")
    
    if not SCHRODINGER_AVAILABLE or not protein_pdb:
        print("DEBUG: Skipping docking - Schrodinger not available or no protein")
        return candidates
    
    from concurrent.futures import ThreadPoolExecutor, as_completed
    
    num_workers = min(4, len(candidates))
    print(f"DEBUG: Starting PARALLEL docking for {len(candidates)} candidates using {num_workers} threads (Glide serialized)")
    
    validated = []
    tasks = [
        (candidate, protein_pdb, design_params, i, len(candidates))
        for i, candidate in enumerate(candidates)
    ]
    
    results_map = {}
    
    with ThreadPoolExecutor(max_workers=num_workers) as executor:
        futures = {executor.submit(dock_single_candidate, task): task[3] for task in tasks}
        
        for future in as_completed(futures):
            try:
                idx, candidate, docking_result, params = future.result()
                results_map[idx] = (candidate, docking_result, params)
            except Exception as e:
                task_idx = futures[future]
                print(f"DEBUG: Parallel docking error for candidate {task_idx}: {e}")
                results_map[task_idx] = (candidates[task_idx], {"docking_performed": False, "docking_score": None, "error": str(e)}, design_params)
    
    for i in range(len(candidates)):
        if i in results_map:
            candidate, docking_result, params = results_map[i]
            candidate["docking"] = docking_result
            
            if not docking_result.get("passed_docking", True):
                candidate["passed_filters"] = False
                if "filter_details" not in candidate:
                    candidate["filter_details"] = []
                candidate["filter_details"].extend(docking_result.get("filter_details", []))
            
            validated.append(candidate)
        else:
            candidates[i]["docking"] = {"docking_performed": False, "docking_score": None}
            validated.append(candidates[i])
    
    print(f"DEBUG: Parallel docking validation complete for {len(validated)} candidates")
    return validated

async def run_precision_pipeline(
    job_id: str,
    gene_name: str,
    dna_sequence: str = None,
    protein_sequence: str = None,
    mutations: List[Dict] = None,
    num_candidates: int = 10,
    design_params: DesignParams = None
):
    """运行精准医疗流程"""
    try:
        PRECISION_JOBS[job_id] = {
            "status": "running",
            "stage": "initialization",
            "progress": 0,
            "started_at": time.time()
        }
        
        gene_info = GENE_SEQUENCES.get(gene_name.upper(), {})
        wt_sequence = protein_sequence or gene_info.get("sequence", "")
        
        if not wt_sequence:
            PRECISION_JOBS[job_id]["status"] = "error"
            PRECISION_JOBS[job_id]["error"] = f"No sequence available for gene {gene_name}"
            return
        
        PRECISION_JOBS[job_id]["stage"] = "wild_type_structure"
        PRECISION_JOBS[job_id]["progress"] = 20
        
        wt_structure = {}
        if ALPHAFOLD_DB_AVAILABLE:
            uniprot_id = gene_info.get("uniprot_id") or GENE_TO_UNIPROT.get(gene_name.upper())
            if uniprot_id:
                wt_structure = fetch_alphafold_structure(uniprot_id)
                print(f"DEBUG: wt_structure status: {wt_structure.get('status')}")
                print(f"DEBUG: wt_structure has pdb_content: {'pdb_content' in wt_structure}")
                if 'pdb_content' in wt_structure:
                    print(f"DEBUG: pdb_content length: {len(wt_structure.get('pdb_content', ''))}")
        
        PRECISION_JOBS[job_id]["wild_type_structure"] = {
            "source": wt_structure.get("source", "alphafold_db"),
            "confidence": wt_structure.get("confidence_scores", {}),
            "available": wt_structure.get("status") == "success"
        }
        PRECISION_JOBS[job_id]["progress"] = 40
        
        detected_mutations = []
        if mutations:
            for m in mutations:
                if isinstance(m, dict):
                    detected_mutations.append({
                        "name": f"{m.get('wild_type', '')}{m.get('position', '')}{m.get('mutant', '')}",
                        "position": m.get("position"),
                        "wild_type": m.get("wild_type"),
                        "mutant": m.get("mutant")
                    })
                else:
                    detected_mutations.append({
                        "name": f"{m.wild_type}{m.position}{m.mutant}",
                        "position": m.position,
                        "wild_type": m.wild_type,
                        "mutant": m.mutant
                    })
        else:
            detected_mutations = KNOWN_MUTATIONS.get(gene_name.upper(), [])[:2]
        
        PRECISION_JOBS[job_id]["stage"] = "mutation_analysis"
        PRECISION_JOBS[job_id]["detected_mutations"] = detected_mutations
        
        mutation_analyses = []
        mutant_structures = []
        
        for mutation in detected_mutations:
            mt_sequence = apply_mutation_to_sequence(
                wt_sequence,
                mutation["position"],
                mutation["wild_type"],
                mutation["mutant"]
            )
            
            mt_structure = {}
            if ALPHAFOLD_LOCAL_AVAILABLE and len(mt_sequence) > 50:
                PRECISION_JOBS[job_id]["stage"] = f"predicting_{mutation['name']}"
                mt_result = run_alphafold3_from_sequence(mt_sequence, f"{gene_name}_{mutation['name']}")
                if mt_result.get("status") == "success":
                    mt_structure = mt_result
            
            impact = analyze_mutation_impact(wt_structure, mt_structure, mutation)
            mutation_analyses.append({
                "mutation": mutation,
                "impact": impact,
                "recommended_drugs": recommend_drugs(gene_name.upper(), mutation.get("name", "")),
                "mt_structure": mt_structure
            })
            
            mutant_structures.append({
                "mutation": mutation["name"],
                "structure_available": mt_structure.get("status") == "success"
            })
        
        PRECISION_JOBS[job_id]["mutation_analyses"] = mutation_analyses
        PRECISION_JOBS[job_id]["mutant_structures"] = mutant_structures
        
        mt_structure_for_docking = None
        for i, ms in enumerate(mutant_structures):
            if ms.get("structure_available") and i < len(mutation_analyses):
                mt_result = mutation_analyses[i].get("mt_structure", {})
                if mt_result.get("pdb_content"):
                    mt_structure_for_docking = mt_result
                    print(f"DEBUG: Found mutant structure for docking")
                    break
        
        PRECISION_JOBS[job_id]["progress"] = 70
        
        PRECISION_JOBS[job_id]["stage"] = "drug_recommendation"
        
        all_drugs = set()
        generated_drugs = []
        drug_recommendation_mode = "unknown"
        
        for analysis in mutation_analyses:
            fda_drugs = analysis.get("recommended_drugs", [])
            for drug in fda_drugs:
                all_drugs.add(drug["name"])
        
        if all_drugs:
            drug_recommendation_mode = "fda_approved"
            PRECISION_JOBS[job_id]["drug_recommendation_mode"] = "FDA批准药物（已知突变）"
        elif has_seed_drugs(gene_name.upper()):
            drug_recommendation_mode = "seed_based"
            PRECISION_JOBS[job_id]["drug_recommendation_mode"] = "基于种子药物改造（未知突变）"
            PRECISION_JOBS[job_id]["stage"] = "drug_generation_seed"
            generated_drugs = generate_drugs_from_seed(gene_name.upper(), num_candidates, design_params)
        else:
            drug_recommendation_mode = "de_novo"
            PRECISION_JOBS[job_id]["drug_recommendation_mode"] = "从零生成（无种子药物）"
            PRECISION_JOBS[job_id]["stage"] = "drug_generation_denovo"
            generated_drugs = generate_drugs_de_novo(gene_name.upper(), num_candidates, design_params)
        
        if generated_drugs and SCHRODINGER_AVAILABLE:
            PRECISION_JOBS[job_id]["stage"] = "docking_validation"
            protein_pdb = wt_structure.get("pdb_content", "")
            
            if not protein_pdb and mt_structure_for_docking:
                protein_pdb = mt_structure_for_docking.get("pdb_content", "")
                if protein_pdb:
                    print(f"DEBUG: Using mutant structure for docking")
            
            print(f"DEBUG: generated_drugs count: {len(generated_drugs)}")
            print(f"DEBUG: SCHRODINGER_AVAILABLE: {SCHRODINGER_AVAILABLE}")
            print(f"DEBUG: protein_pdb length: {len(protein_pdb) if protein_pdb else 0}")
            if protein_pdb:
                generated_drugs = validate_candidates_with_docking(
                    generated_drugs, 
                    protein_pdb, 
                    design_params
                )
                PRECISION_JOBS[job_id]["docking_performed"] = True
            else:
                print("DEBUG: No protein_pdb available for docking")
                PRECISION_JOBS[job_id]["docking_performed"] = False
                PRECISION_JOBS[job_id]["docking_note"] = "No protein structure available"
        else:
            if not generated_drugs:
                print("DEBUG: No generated_drugs, skipping docking")
            if not SCHRODINGER_AVAILABLE:
                print("DEBUG: Schrodinger not available")
        
        PRECISION_JOBS[job_id]["recommended_drugs"] = list(all_drugs)
        PRECISION_JOBS[job_id]["generated_drugs"] = generated_drugs
        PRECISION_JOBS[job_id]["drug_mode"] = drug_recommendation_mode
        PRECISION_JOBS[job_id]["schrodinger_used"] = SCHRODINGER_AVAILABLE and len(generated_drugs) > 0
        PRECISION_JOBS[job_id]["iterations"] = max([d.get("iteration", 1) for d in generated_drugs]) if generated_drugs else 1
        PRECISION_JOBS[job_id]["progress"] = 100
        PRECISION_JOBS[job_id]["status"] = "completed"
        PRECISION_JOBS[job_id]["completed_at"] = time.time()
        PRECISION_JOBS[job_id]["elapsed"] = time.time() - PRECISION_JOBS[job_id]["started_at"]
        
    except Exception as e:
        PRECISION_JOBS[job_id]["status"] = "error"
        PRECISION_JOBS[job_id]["error"] = str(e)

@router.post("/analyze")
async def start_analysis(request: PrecisionRequest, background_tasks: BackgroundTasks):
    """
    启动精准医疗分析
    
    流程:
    1. 获取野生型蛋白质结构 (AlphaFold DB)
    2. 应用突变生成突变序列
    3. 预测突变蛋白质结构 (本地AlphaFold3)
    4. 分析结构差异
    5. 推荐针对性药物（支持参数约束和迭代优化）
    """
    job_id = f"precision_{uuid.uuid4().hex[:8]}"
    
    mutations = None
    if request.mutations:
        mutations = [m.dict() for m in request.mutations]
    
    background_tasks.add_task(
        run_precision_pipeline,
        job_id,
        request.gene_name,
        request.dna_sequence,
        request.protein_sequence,
        mutations,
        request.num_candidates,
        request.design_params
    )
    
    return {
        "job_id": job_id,
        "status": "started",
        "message": f"Precision medicine analysis started for {request.gene_name}"
    }

@router.get("/status/{job_id}")
async def get_status(job_id: str):
    """获取分析状态"""
    if job_id not in PRECISION_JOBS:
        return {"error": "Job not found"}
    return PRECISION_JOBS[job_id]

@router.get("/result/{job_id}")
async def get_result(job_id: str):
    """获取完整结果"""
    if job_id not in PRECISION_JOBS:
        return {"error": "Job not found"}
    
    job = PRECISION_JOBS[job_id]
    if job["status"] != "completed":
        return {"status": job["status"], "progress": job.get("progress", 0)}
    
    return job

@router.get("/mutations/{gene_name}")
async def get_known_mutations(gene_name: str):
    """获取已知突变列表"""
    mutations = KNOWN_MUTATIONS.get(gene_name.upper(), [])
    return {"gene": gene_name.upper(), "mutations": mutations}

@router.get("/drugs/{gene_name}/{mutation_name}")
async def get_drugs_for_mutation(gene_name: str, mutation_name: str):
    """获取针对特定突变的药物"""
    drugs = recommend_drugs(gene_name.upper(), mutation_name)
    return {"gene": gene_name.upper(), "mutation": mutation_name, "drugs": drugs}

@router.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "healthy",
        "alphafold_db": ALPHAFOLD_DB_AVAILABLE,
        "alphafold_local": ALPHAFOLD_LOCAL_AVAILABLE,
        "admet": ADMET_AVAILABLE,
        "supported_genes": list(GENE_SEQUENCES.keys())
    }
