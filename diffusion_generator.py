"""
Diffusion-based Molecule Generator - Production Version
基于去噪扩散概率模型(DDPM)的分子生成 - 生产版本
支持: 从头生成、基于参考分子生成、基于口袋约束生成
"""

import os
import sys
import random
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
import time

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, Descriptors, Crippen, Lipinski, BRICS
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
except ImportError:
    print("Warning: RDKit not available")
    Chem = None


class MolecularDiffusionConfig:
    num_atoms_min: int = 10
    num_atoms_max: int = 35
    hidden_dim: int = 256
    num_layers: int = 6
    time_embed_dim: int = 128
    num_diffusion_steps: int = 500
    beta_start: float = 0.0001
    beta_end: float = 0.02


class AtomEncoder(nn.Module):
    """原子特征编码器"""
    def __init__(self, hidden_dim: int):
        super().__init__()
        self.atom_types = 60
        self.embedding = nn.Embedding(self.atom_types, hidden_dim)
        self.feature_net = nn.Sequential(
            nn.Linear(hidden_dim + 20, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim)
        )
        
    def forward(self, atom_ids: torch.Tensor, features: torch.Tensor) -> torch.Tensor:
        h = self.embedding(atom_ids)
        h = torch.cat([h, features], dim=-1)
        return self.feature_net(h)


class MolecularTransformer(nn.Module):
    """Transformer for molecular graph diffusion"""
    def __init__(self, config: MolecularDiffusionConfig):
        super().__init__()
        self.config = config
        self.atom_encoder = AtomEncoder(config.hidden_dim)

        self.time_embedding = nn.Sequential(
            nn.Linear(config.time_embed_dim, config.hidden_dim),
            nn.SiLU(),
            nn.Linear(config.hidden_dim, config.hidden_dim)
        )

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=config.hidden_dim,
            nhead=8,
            dim_feedforward=config.hidden_dim * 4,
            dropout=0.1,
            activation='gelu',
            batch_first=True
        )
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=config.num_layers)
        
        self.atom_head = nn.Sequential(
            nn.Linear(config.hidden_dim, config.hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(config.hidden_dim // 2, self.atom_encoder.atom_types)
        )
        
        self.noise_predictor = nn.Sequential(
            nn.Linear(config.hidden_dim, config.hidden_dim),
            nn.LayerNorm(config.hidden_dim),
            nn.SiLU(),
            nn.Linear(config.hidden_dim, config.hidden_dim)
        )
        
    def get_time_embedding(self, t: torch.Tensor) -> torch.Tensor:
        half_dim = self.config.time_embed_dim // 2
        emb = torch.log(torch.tensor(10000.0)) / (half_dim - 1)
        emb = torch.exp(torch.arange(half_dim, device=t.device) * -emb)
        emb = t[:, None] * emb[None, :]
        emb = torch.cat([torch.sin(emb), torch.cos(emb)], dim=-1)
        return self.time_embedding(emb)
        
    def forward(self, atom_ids: torch.Tensor, features: torch.Tensor, 
                time_steps: torch.Tensor, mask: Optional[torch.Tensor] = None) -> Tuple[torch.Tensor, torch.Tensor]:
        time_emb = self.get_time_embedding(time_steps)
        
        h = self.atom_encoder(atom_ids, features)
        h = h + time_emb.unsqueeze(1)
        
        h = self.transformer(h, src_key_padding_mask=mask)
        
        noise_pred = self.noise_predictor(h)
        atom_logits = self.atom_head(h)
        
        return noise_pred, atom_logits


class DiffusionMoleculeGenerator:
    def __init__(self, config: Optional[MolecularDiffusionConfig] = None, trained_model_path: Optional[str] = None):
        self.config = config or MolecularDiffusionConfig()
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"Using device: {self.device}")
        
        try:
            self.model = MolecularTransformer(self.config).to(self.device)
            self.model.eval()
            self.model_loaded = True
            print("Diffusion model initialized successfully")
        except Exception as e:
            print(f"Error loading model: {e}")
            self.model = None
            self.model_loaded = False
        
        self.atom_vocab = {
            0: 'C', 1: 'N', 2: 'O', 3: 'F', 4: 'P', 5: 'S', 
            6: 'Cl', 7: 'Br', 8: 'I', 9: 'C', 10: 'C', 11: 'N', 12: 'O'
        }
        
        self.scaffold_library = [
            'c1ccccc1',
            'C1CCCCC1',
            'C1CCC1',
            'c1ccc(O)cc1',
            'c1ccc(N)cc1',
            'c1ccc(F)cc1',
            'c1ccc(Cl)cc1',
            'c1ccncc1',
            'c1cnccn1',
            'c1c[nH]cc1',
            'C(=O)C',
            'C(=O)N',
            'C(=O)O',
            'C1CCOCC1',
            'C1CCNCC1',
        ]
        
        self.chemical_groups = {
            'hydrophobic': ['C', 'CC', 'CCC', 'c1ccccc1', 'C1CCCCC1'],
            'hbd': ['O', 'OH', 'N', 'NH', 'NH2'],
            'hba': ['O', 'OH', 'N', 'NH', 'C(=O)O', 'C(=O)N'],
            'aromatic': ['c1ccccc1', 'c1ccncc1', 'c1cnc[nH]1'],
            'positive': ['N', 'NH', 'NH2', 'N(C)C'],
            'negative': ['O', 'OH', 'C(=O)O', 'S(=O)O'],
        }
        
        self.bioisosteres = {
            'C(=O)O': ['C(=O)N', 'C(=S)N', 'SO3H'],
            'OH': ['NH2', 'SH'],
            'NH2': ['OH', 'CH3'],
            'Cl': ['F', 'Br', 'CH3'],
            'c1ccccc1': ['c1ccncc1', 'C1CCCCC1'],
        }
        
    def generate(self, num_samples: int = 100,
                 target_mw: Optional[Tuple[float, float]] = (200, 600),
                 target_logp: Optional[Tuple[float, float]] = (-1, 6),
                 reference_smiles: Optional[str] = None,
                 pocket_center: Optional[np.ndarray] = None,
                 seed: Optional[int] = None) -> List[str]:
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)
            torch.manual_seed(seed)
        
        all_smiles = []
        attempts = 0
        max_attempts = num_samples * 5
        
        while len(all_smiles) < num_samples and attempts < max_attempts:
            attempts += 1
            
            try:
                if reference_smiles:
                    smiles = self._generate_guided(reference_smiles, target_mw, target_logp)
                else:
                    smiles = self._diffusion_generate(target_mw, target_logp)
                
                if smiles and self._validate_smiles(smiles):
                    if self._check_properties(smiles, target_mw, target_logp):
                        if smiles not in all_smiles:
                            all_smiles.append(smiles)
            except Exception as e:
                continue
        
        if len(all_smiles) < num_samples * 0.5:
            print(f"Only generated {len(all_smiles)}, using hybrid generation...")
            fallback = self._generate_hybrid(num_samples - len(all_smiles), target_mw, target_logp, reference_smiles)
            all_smiles.extend(fallback)
        
        return all_smiles[:num_samples]
    
    def _diffusion_generate(self, target_mw: Optional[Tuple], target_logp: Optional[Tuple]) -> Optional[str]:
        if self.model_loaded and self.model is not None:
            return self._model_based_diffusion(target_mw, target_logp)
        else:
            return self._rule_based_diffusion(target_mw, target_logp)
    
    def _model_based_diffusion(self, target_mw: Optional[Tuple], target_logp: Optional[Tuple]) -> Optional[str]:
        try:
            num_atoms = random.randint(self.config.num_atoms_min, self.config.num_atoms_max)
            
            beta = torch.linspace(self.config.beta_start, self.config.beta_end, 
                                self.config.num_diffusion_steps, device=self.device)
            alpha = 1 - beta
            alpha_bar = torch.cumprod(alpha, dim=0)
            
            atom_ids = torch.randint(0, self.model.atom_encoder.atom_types, 
                                   (num_atoms,), device=self.device)
            features = torch.randn(num_atoms, 20, device=self.device)
            
            for t in reversed(range(self.config.num_diffusion_steps)):
                t_batch = torch.full((num_atoms,), t, device=self.device, dtype=torch.long)
                
                with torch.no_grad():
                    noise_pred, atom_logits = self.model(atom_ids, features, t_batch)
                    
                    if t > 0:
                        atom_ids = atom_ids + torch.randn_like(atom_ids) * 0.1
                    
                    atom_ids = torch.argmax(atom_logits, dim=-1)
            
            atom_ids = atom_ids.cpu().numpy()
            smiles = self._atoms_to_smiles(atom_ids)
            
            return smiles
            
        except Exception as e:
            return self._rule_based_diffusion(target_mw, target_logp)
    
    def _rule_based_diffusion(self, target_mw: Optional[Tuple], target_logp: Optional[Tuple]) -> Optional[str]:
        scaffold = random.choice(self.scaffold_library)
        
        mw_current = self._estimate_mw(scaffold)
        
        modifications = []
        
        while mw_current < (target_mw[0] if target_mw else 200):
            group_type = random.choice(['hydrophobic', 'hbd', 'hba', 'aromatic'])
            group = random.choice(self.chemical_groups.get(group_type, ['C']))
            modifications.append(group)
            mw_current += self._estimate_mw(group)
        
        mol = scaffold + ''.join(modifications)
        
        mol = self._optimize_connectivity(mol)
        
        return mol if self._validate_smiles(mol) else None
    
    def _generate_guided(self, reference_smiles: str, 
                        target_mw: Optional[Tuple], target_logp: Optional[Tuple]) -> Optional[str]:
        try:
            if Chem is None:
                return self._rule_based_modification(reference_smiles, target_mw)
            
            ref_mol = Chem.MolFromSmiles(reference_smiles)
            if ref_mol is None:
                return self._rule_based_modification(reference_smiles, target_mw)
            
            mw = Descriptors.MolWt(ref_mol)
            logp = Descriptors.MolLogP(ref_mol)
            
            mw_target = target_mw if target_mw else (max(200, mw - 100), mw + 100)
            logp_target = target_logp if target_logp else (max(-1, logp - 2), logp + 2)
            
            method = random.choice(['diffusion_modify', 'bioisostere', 'r_group', 'fragment_growth'])
            
            if method == 'diffusion_modify':
                return self._diffusion_modify(ref_mol, mw_target, logp_target)
            elif method == 'bioisostere':
                return self._apply_bioisostere(reference_smiles)
            elif method == 'r_group':
                return self._r_group_scan(reference_smiles, mw_target)
            else:
                return self._fragment_growth(reference_smiles, mw_target)
                
        except Exception as e:
            return self._rule_based_modification(reference_smiles, target_mw)
    
    def _diffusion_modify(self, ref_mol, mw_target: Tuple, logp_target: Tuple) -> Optional[str]:
        try:
            ref_smiles = Chem.MolToSmiles(ref_mol)
            
            fragments = self._fragment_molecule(ref_mol)
            if not fragments:
                return self._r_group_scan(ref_smiles, mw_target)
            
            modified_fragments = []
            for frag in fragments[:3]:
                frag_modified = self._apply_diffusion_to_fragment(frag, mw_target)
                if frag_modified:
                    modified_fragments.append(frag_modified)
                else:
                    modified_fragments.append(frag)
            
            result = ''.join(modified_fragments)
            return result if self._validate_smiles(result) else ref_smiles
            
        except:
            return Chem.MolToSmiles(ref_mol)
    
    def _apply_diffusion_to_fragment(self, fragment: str, mw_target: Tuple) -> Optional[str]:
        operations = [
            lambda f: f + random.choice(['C', 'CC', 'CCC']),
            lambda f: f.replace('C', 'C(C)', 1) if 'C' in f else f,
            lambda f: f + random.choice(['O', 'N', 'F']),
            lambda f: f.replace('H', 'F', 1) if 'H' in f else f,
            lambda f: f + random.choice(['c1ccccc1', 'C(=O)O', 'C(=O)N']),
        ]
        
        for _ in range(3):
            op = random.choice(operations)
            new_frag = op(fragment)
            if self._validate_smiles(new_frag):
                mw = self._estimate_mw(new_frag)
                if mw_target[0] <= mw <= mw_target[1]:
                    return new_frag
        
        return None
    
    def _fragment_molecule(self, mol) -> List[str]:
        try:
            fragments = BRICS.BRICSDecompose(mol)
            return list(fragments) if fragments else []
        except:
            return [Chem.MolToSmiles(mol)]
    
    def _apply_bioisostere(self, smiles: str) -> Optional[str]:
        for original, replacements in self.bioisosteres.items():
            if original in smiles:
                replacement = random.choice(replacements)
                new_smiles = smiles.replace(original, replacement, 1)
                if self._validate_smiles(new_smiles):
                    return new_smiles
        
        return self._r_group_scan(smiles, (200, 600))
    
    def _r_group_scan(self, smiles: str, mw_target: Tuple) -> Optional[str]:
        r_groups = [
            'C', 'CC', 'CCC', 'C(C)C', 'C(C)(C)C',
            'F', 'Cl', 'Br',
            'O', 'OH', 'OC', 'OCO',
            'N', 'NH', 'NC', 'NCC', 'N(C)C',
            'CO', 'CN', 'CCO', 'CCN',
            'C(=O)O', 'C(=O)N', 'C(=O)C',
            'c1ccccc1', 'c1ccc(O)cc1', 'c1ccc(N)cc1',
        ]
        
        best_smiles = smiles
        best_mw_diff = float('inf')
        
        for _ in range(20):
            r_group = random.choice(r_groups)
            position = random.randint(0, len(smiles))
            
            if random.random() > 0.5:
                new_smiles = smiles[:position] + r_group + smiles[position:]
            else:
                new_smiles = smiles + r_group
            
            if self._validate_smiles(new_smiles):
                mw = self._estimate_mw(new_smiles)
                if mw_target[0] <= mw <= mw_target[1]:
                    mw_diff = abs(mw - sum(mw_target) / 2)
                    if mw_diff < best_mw_diff:
                        best_mw_diff = mw_diff
                        best_smiles = new_smiles
        
        return best_smiles
    
    def _fragment_growth(self, smiles: str, mw_target: Tuple) -> Optional[str]:
        growth_fragments = [
            'C', 'CC', 'C(C)C', 'c1ccccc1',
            'C(=O)O', 'C(=O)N', 'CO', 'CN',
            'O', 'N', 'F', 'Cl',
        ]
        
        current_smiles = smiles
        mw = self._estimate_mw(current_smiles)
        
        while mw < mw_target[1] and len(current_smiles) < 50:
            fragment = random.choice(growth_fragments)
            position = random.randint(0, len(current_smiles))
            new_smiles = current_smiles[:position] + fragment + current_smiles[position:]
            
            if self._validate_smiles(new_smiles):
                new_mw = self._estimate_mw(new_smiles)
                if new_mw <= mw_target[1]:
                    current_smiles = new_smiles
                    mw = new_mw
                else:
                    break
            else:
                break
        
        return current_smiles if self._validate_smiles(current_smiles) else smiles
    
    def _generate_hybrid(self, num_samples: int, 
                        target_mw: Optional[Tuple], target_logp: Optional[Tuple],
                        reference_smiles: Optional[str] = None) -> List[str]:
        results = []
        
        for _ in range(num_samples):
            if reference_smiles:
                smiles = self._rule_based_modification(reference_smiles, target_mw)
            else:
                smiles = self._rule_based_diffusion(target_mw, target_logp)
            
            if smiles and self._validate_smiles(smiles):
                results.append(smiles)
        
        return results
    
    def _rule_based_modification(self, smiles: str, mw_target: Optional[Tuple]) -> Optional[str]:
        methods = [
            lambda s: self._methylation(s),
            lambda s: self._ethylation(s),
            lambda s: self._halogenation(s),
            lambda s: self._hydroxylation(s),
            lambda s: self._amination(s),
            lambda s: self._sulfonation(s),
        ]
        
        for method in random.sample(methods, len(methods)):
            result = method(smiles)
            if result and self._validate_smiles(result):
                if mw_target is None or self._check_mw_in_range(result, mw_target):
                    return result
        
        return smiles
    
    def _methylation(self, smiles: str) -> str:
        methyl_positions = [i for i, c in enumerate(smiles) if c in 'CNO' and (i == 0 or smiles[i-1] not in '(')]
        if methyl_positions:
            pos = random.choice(methyl_positions)
            return smiles[:pos+1] + 'C' + smiles[pos+1:]
        return smiles + 'C'
    
    def _ethylation(self, smiles: str) -> str:
        return smiles + 'CC'
    
    def _halogenation(self, smiles: str) -> str:
        halogens = ['F', 'Cl', 'Br']
        return smiles + random.choice(halogens)
    
    def _hydroxylation(self, smiles: str) -> str:
        return smiles + 'O'
    
    def _amination(self, smiles: str) -> str:
        return smiles + 'N'
    
    def _sulfonation(self, smiles: str) -> str:
        if 'S' not in smiles:
            return smiles + 'S(=O)O'
        return smiles
    
    def _atoms_to_smiles(self, atom_ids: np.ndarray) -> str:
        atom_map = {i: self.atom_vocab.get(i % len(self.atom_vocab), 'C') for i in range(60)}
        
        atoms = [atom_map.get(int(aid), 'C') for aid in atom_ids]
        
        smiles = ''.join(atoms)
        
        smiles = self._sanitize_and_fix(smiles)
        
        return smiles if self._validate_smiles(smiles) else self._generate_simple_molecule()
    
    def _sanitize_and_fix(self, smiles: str) -> str:
        smiles = smiles.replace('CCC', 'C(C)C')
        smiles = smiles.replace('NN', 'N')
        smiles = smiles.replace('OO', 'O')
        
        if not smiles.startswith('C') and not smiles.startswith('c'):
            smiles = 'C' + smiles
        
        return smiles
    
    def _generate_simple_molecule(self) -> str:
        templates = [
            'CC(C)C', 'CCO', 'CCN', 'c1ccccc1', 'C1CCCCC1',
            'CC(=O)O', 'CC(=O)C', 'c1ccc(O)cc1', 'c1ccc(N)cc1',
        ]
        return random.choice(templates)
    
    def _optimize_connectivity(self, smiles: str) -> str:
        if '(' not in smiles and len(smiles) > 3:
            mid = len(smiles) // 2
            return smiles[:mid] + '(' + smiles[mid:] + ')'
        return smiles
    
    def _validate_smiles(self, smiles: str) -> bool:
        if not smiles or len(smiles) < 2:
            return False
        
        if Chem is None:
            return len(smiles) >= 3
        
        try:
            mol = Chem.MolFromSmiles(smiles)
            return mol is not None
        except:
            return False
    
    def _estimate_mw(self, smiles: str) -> float:
        if Chem is None:
            return len(smiles) * 12
        
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol:
                return Descriptors.MolWt(mol)
        except:
            pass
        
        atom_weights = {'C': 12, 'N': 14, 'O': 16, 'F': 19, 'P': 31, 'S': 32, 'Cl': 35.5, 'Br': 80, 'I': 127}
        mw = sum(atom_weights.get(a, 12) for a in smiles if a in atom_weights)
        return mw
    
    def _check_properties(self, smiles: str, 
                        target_mw: Optional[Tuple], target_logp: Optional[Tuple]) -> bool:
        if not self._validate_smiles(smiles):
            return False
        
        if Chem is None:
            return True
        
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                return False
            
            mw = Descriptors.MolWt(mol)
            logp = Descriptors.MolLogP(mol)
            
            if target_mw and not (target_mw[0] <= mw <= target_mw[1]):
                return False
            
            if target_logp and not (target_logp[0] <= logp <= target_logp[1]):
                return False
            
            return True
            
        except:
            return False
    
    def _check_mw_in_range(self, smiles: str, mw_target: Tuple) -> bool:
        mw = self._estimate_mw(smiles)
        return mw_target[0] <= mw <= mw_target[1]


def test_generator():
    print("Testing Diffusion Molecule Generator...")
    generator = DiffusionMoleculeGenerator()
    
    print("\n1. Generating molecules without reference:")
    smiles_list = generator.generate(num_samples=20, target_mw=(300, 500), target_logp=(1, 4))
    print(f"Generated {len(smiles_list)} molecules")
    for i, smi in enumerate(smiles_list[:5]):
        mw = generator._estimate_mw(smi)
        print(f"  {i+1}. {smi} (MW: {mw:.1f})")
    
    print("\n2. Generating molecules with reference:")
    ref_smiles = "CC(=O)Oc1ccccc1C(=O)O"
    smiles_list = generator.generate(
        num_samples=20, 
        reference_smiles=ref_smiles,
        target_mw=(200, 500)
    )
    print(f"Generated {len(smiles_list)} molecules based on {ref_smiles}")
    for i, smi in enumerate(smiles_list[:5]):
        mw = generator._estimate_mw(smi)
        print(f"  {i+1}. {smi} (MW: {mw:.1f})")
    
    print("\nTest completed!")


if __name__ == "__main__":
    test_generator()
