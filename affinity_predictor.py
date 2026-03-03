"""
Affinity Predictor Module
功能: 实现3D等变图神经网络用于预测分子-蛋白复合物的结合亲和力
"""

import os
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import List, Dict, Optional, Tuple, Union
from dataclasses import dataclass

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
except ImportError:
    raise ImportError("RDKit is required")

try:
    import torch_geometric
    from torch_geometric.nn import MessagePassing
    from torch_geometric.utils import softmax
    PYG_AVAILABLE = True
except ImportError:
    PYG_AVAILABLE = False
    MessagePassing = object
    print("Warning: PyTorch Geometric not available")


EPSILON = 1e-6


def atom_to_feature_vector(atom: Chem.Atom) -> np.ndarray:
    """
    将RDKit原子转换为特征向量
    
    Args:
        atom: RDKit原子
        
    Returns:
        特征向量
    """
    return np.array([
        atom.GetAtomicNum(),
        atom.GetDegree(),
        atom.GetFormalCharge(),
        atom.GetTotalNumHs(),
        atom.GetTotalValence(),
        int(atom.GetHybridization()),
        int(atom.GetIsAromatic()),
        int(atom.IsInRing()),
        atom.GetMass()
    ], dtype=np.float32)


def mol_to_3d_graph_data(mol: Chem.Mol, pocket_center: Tuple[float, float, float] = None) -> Dict:
    """
    将RDKit分子转换为3D图数据
    
    Args:
        mol: RDKit分子对象
        pocket_center: 口袋中心坐标
        
    Returns:
        3D图数据字典
    """
    if mol is None:
        return None
    
    try:
        if not mol.GetConformer():
            mol = Chem.AddHs(mol)
            AllChem.EmbedMolecule(mol, randomSeed=42)
            AllChem.MMFFOptimizeMolecule(mol)
            mol = Chem.RemoveHs(mol)
        
        conf = mol.GetConformer()
        
        atom_features = []
        positions = []
        
        for atom in mol.GetAtoms():
            features = atom_to_feature_vector(atom)
            atom_features.append(features)
            
            pos = conf.GetAtomPosition(atom.GetIdx())
            positions.append([pos.x, pos.y, pos.z])
        
        edge_index = []
        edge_features = []
        
        for bond in mol.GetBonds():
            i = bond.GetBeginAtomIdx()
            j = bond.GetEndAtomIdx()
            
            edge_index.append([i, j])
            edge_index.append([j, i])
            
            bond_type = {
                Chem.BondType.SINGLE: 0,
                Chem.BondType.DOUBLE: 1,
                Chem.BondType.TRIPLE: 2,
                Chem.BondType.AROMATIC: 3
            }.get(bond.GetBondType(), 0)
            
            edge_features.append([bond_type])
            edge_features.append([bond_type])
        
        return {
            'atom_features': np.array(atom_features, dtype=np.float32),
            'positions': np.array(positions, dtype=np.float32),
            'edge_index': np.array(edge_index, dtype=np.int64).T if edge_index else np.zeros((2, 0)),
            'edge_features': np.array(edge_features, dtype=np.float32),
            'num_atoms': len(atom_features)
        }
        
    except Exception as e:
        print(f"Error converting molecule to 3D graph: {e}")
        return None


class EGNNLayer(MessagePassing):
    """
    等变图神经网络层 (Equivariant Graph Neural Network)
    基于 E(n) 等变图神经网络的简化实现
    """
    
    def __init__(self, node_dim: int, edge_dim: int, hidden_dim: int):
        """
        初始化EGNN层
        
        Args:
            node_dim: 节点特征维度
            edge_dim: 边特征维度
            hidden_dim: 隐藏层维度
        """
        super().__init__(aggr='mean', node_dim=0)
        
        self.node_mlp = nn.Sequential(
            nn.Linear(node_dim * 2 + edge_dim + 1, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, node_dim)
        )
        
        self.coord_mlp = nn.Sequential(
            nn.Linear(hidden_dim + node_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )
        
        self.node_dim = node_dim
        self.hidden_dim = hidden_dim
        
    def forward(self, x, edge_index, edge_attr, pos):
        """
        前向传播
        
        Args:
            x: 节点特征 [N, node_dim]
            edge_index: 边索引 [2, E]
            edge_attr: 边特征 [E, edge_dim]
            pos: 节点坐标 [N, 3]
            
        Returns:
            更新后的节点特征和坐标
        """
        row, col = edge_index
        
        rel_pos = pos[col] - pos[row]
        dist = torch.norm(rel_pos, dim=-1, keepdim=True).clamp(min=EPSILON)
        
        msg_input = torch.cat([x[row], x[col], edge_attr, dist], dim=-1)
        msg = self.node_mlp(msg_input)
        
        x_out = self.propagate(edge_index, x=x, msg=msg)
        
        coord_diff = rel_pos / dist
        coord_msg = torch.cat([msg, x[row]], dim=-1)
        coord_weight = torch.sigmoid(self.coord_mlp(coord_msg))
        
        pos_update = (coord_diff * coord_weight).sum(dim=0)
        pos_out = pos + pos_update
        
        return x_out, pos_out
    
    def message(self, x_j, msg):
        """消息函数"""
        return msg


class EquivariantGNN(nn.Module):
    """等变图神经网络"""
    
    def __init__(self, node_dim: int = 27, hidden_dim: int = 128, 
                 num_layers: int = 4, output_dim: int = 1):
        """
        初始化模型
        
        Args:
            node_dim: 节点特征维度
            hidden_dim: 隐藏层维度
            num_layers: 层数
            output_dim: 输出维度
        """
        super().__init__()
        
        self.node_embedding = nn.Linear(node_dim, hidden_dim)
        
        self.egnn_layers = nn.ModuleList([
            EGNNLayer(hidden_dim, 4, hidden_dim)
            for _ in range(num_layers)
        ])
        
        self.output_mlp = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, output_dim)
        )
        
    def forward(self, atom_features, edge_index, edge_features, positions, batch=None):
        """
        前向传播
        
        Args:
            atom_features: 原子特征 [N, node_dim]
            edge_index: 边索引 [2, E]
            edge_features: 边特征 [E, edge_dim]
            positions: 3D坐标 [N, 3]
            batch: 批次信息
            
        Returns:
            亲和力预测值
        """
        x = self.node_embedding(atom_features)
        
        for layer in self.egnn_layers:
            x, positions = layer(x, edge_index, edge_features, positions)
        
        if batch is not None:
            x = torch_geometric.nn.global_mean_pool(x, batch)
        else:
            x = x.mean(dim=0, keepdim=True)
        
        output = self.output_mlp(x)
        
        return output


class LigandProteinComplexEncoder:
    """配体-蛋白复合物编码器"""
    
    def __init__(self, distance_cutoff: float = 8.0):
        """
        初始化编码器
        
        Args:
            distance_cutoff: 距离截断值（Å）
        """
        self.distance_cutoff = distance_cutoff
        
    def encode_complex(self, ligand_mol: Chem.Mol, 
                       protein_positions: np.ndarray,
                       protein_features: np.ndarray,
                       ligand_pocket_center: Tuple[float, float, float] = None) -> Dict:
        """
        编码配体-蛋白复合物
        
        Args:
            ligand_mol: 配体分子
            protein_positions: 蛋白口袋原子坐标
            protein_features: 蛋白原子特征
            ligand_pocket_center: 配体口袋中心
            
        Returns:
            复合物图数据
        """
        ligand_graph = mol_to_3d_graph_data(ligand_mol, ligand_pocket_center)
        
        if ligand_graph is None:
            return None
        
        ligand_pos = torch.tensor(ligand_graph['positions'], dtype=torch.float32)
        protein_pos = torch.tensor(protein_positions, dtype=torch.float32)
        
        edge_index_ligand = ligand_graph['edge_index']
        
        all_pos = torch.cat([ligand_pos, protein_pos], dim=0)
        
        edge_index_complex = []
        edge_features_complex = []
        
        n_ligand = len(ligand_pos)
        n_protein = len(protein_pos)
        
        for i in range(n_ligand):
            for j in range(n_ligand):
                if i != j:
                    dist = torch.norm(ligand_pos[i] - ligand_pos[j])
                    if dist < self.distance_cutoff:
                        edge_index_complex.append([i, j])
                        edge_features_complex.append([0])
        
        for i in range(n_ligand):
            for j in range(n_protein):
                dist = torch.norm(ligand_pos[i] - protein_pos[j])
                if dist < self.distance_cutoff:
                    edge_index_complex.append([i, n_ligand + j])
                    edge_features_complex.append([1])
        
        for i in range(n_protein):
            for j in range(n_protein):
                if i != j:
                    dist = torch.norm(protein_pos[i] - protein_pos[j])
                    if dist < self.distance_cutoff:
                        edge_index_complex.append([n_ligand + i, n_ligand + j])
                        edge_features_complex.append([2])
        
        if edge_index_complex:
            edge_index_complex = torch.tensor(edge_index_complex, dtype=torch.long).t()
            edge_features_complex = torch.tensor(edge_features_complex, dtype=torch.float32)
        else:
            edge_index_complex = torch.zeros((2, 0), dtype=torch.long)
            edge_features_complex = torch.zeros((0, 1), dtype=torch.float32)
        
        ligand_features = torch.tensor(ligand_graph['atom_features'], dtype=torch.float32)
        protein_features = torch.tensor(protein_features, dtype=torch.float32)
        
        all_features = torch.cat([ligand_features, protein_features], dim=0)
        
        return {
            'atom_features': all_features,
            'edge_index': edge_index_complex,
            'edge_features': edge_features_complex,
            'positions': all_pos,
            'num_ligand_atoms': n_ligand
        }


class AffinityPredictor:
    """结合亲和力预测器"""
    
    def __init__(self, model_path: str = None, device: str = 'cpu'):
        """
        初始化预测器
        
        Args:
            model_path: 模型权重路径
            device: 设备
        """
        self.device = device
        self.model = None
        self.encoder = LigandProteinComplexEncoder()
        
        if model_path and os.path.exists(model_path):
            self._load_model(model_path)
        else:
            print("No pretrained model provided. Using heuristic scoring.")
    
    def _load_model(self, model_path: str):
        """加载模型"""
        try:
            if PYG_AVAILABLE:
                self.model = EquivariantGNN(node_dim=27, hidden_dim=128, num_layers=4)
                self.model.load_state_dict(torch.load(model_path, map_location=self.device))
                self.model.to(self.device)
                self.model.eval()
        except Exception as e:
            print(f"Error loading model: {e}")
    
    def _extract_protein_features(self, pdb_path: str, 
                                  pocket_center: Tuple[float, float, float],
                                  pocket_radius: float = 10.0) -> Tuple[np.ndarray, np.ndarray]:
        """
        从PDB文件提取蛋白口袋特征
        
        Args:
            pdb_path: PDB文件路径
            pocket_center: 口袋中心
            pocket_radius: 口袋半径
            
        Returns:
            (原子坐标, 原子特征)
        """
        try:
            mol = Chem.MolFromPDBFile(pdb_path)
            if mol is None:
                return np.array([]), np.array([])
            
            conf = mol.GetConformer()
            
            positions = []
            features = []
            
            center = np.array(pocket_center)
            
            for atom in mol.GetAtoms():
                pos = conf.GetAtomPosition(atom.GetIdx())
                pos_array = np.array([pos.x, pos.y, pos.z])
                
                dist = np.linalg.norm(pos_array - center)
                
                if dist < pocket_radius:
                    positions.append(pos_array)
                    features.append(atom_to_feature_vector(atom))
            
            return np.array(positions), np.array(features)
            
        except Exception as e:
            print(f"Error extracting protein features: {e}")
            return np.array([]), np.array([])
    
    def _heuristic_scoring(self, ligand_mol: Chem.Mol, 
                          pocket_center: Tuple[float, float, float]) -> float:
        """
        启发式打分（当没有训练模型时使用）
        
        Args:
            ligand_mol: 配体分子
            pocket_center: 口袋中心
            
        Returns:
            预测的结合亲和力分数
        """
        try:
            if not ligand_mol.GetConformer():
                return 0.0
            
            conf = ligand_mol.GetConformer()
            
            center = np.array(pocket_center)
            
            ligand_center = np.mean([
                np.array(conf.GetAtomPosition(i)) 
                for i in range(ligand_mol.GetNumAtoms())
            ], axis=0)
            
            distance_score = -np.linalg.norm(ligand_center - center)
            
            num_rotatable = sum(
                1 for bond in ligand_mol.GetBonds() 
                if bond.GetBondType() == Chem.BondType.SINGLE and 
                not bond.IsInRing() and 
                bond.GetBeginAtom().GetAtomicNum() != 1 and
                bond.GetEndAtom().GetAtomicNum() != 1
            )
            
            rotatable_penalty = -0.1 * num_rotatable
            
            aromatic_count = sum(
                1 for atom in ligand_mol.GetAtoms() 
                if atom.GetIsAromatic()
            )
            aromatic_bonus = 0.05 * aromatic_count
            
            score = distance_score + rotatable_penalty + aromatic_bonus
            
            return score
            
        except Exception as e:
            print(f"Error in heuristic scoring: {e}")
            return 0.0
    
    def predict(self, protein_file: str, 
                ligand_mol: Chem.Mol, 
                pocket_center: Tuple[float, float, float]) -> float:
        """
        预测结合亲和力
        
        Args:
            protein_file: 蛋白PDB文件路径
            ligand_mol: 配体分子对象
            pocket_center: 口袋中心坐标
            
        Returns:
            预测的结合亲和力 (pKi/pKd 或打分)
        """
        if self.model is None:
            return self._heuristic_scoring(ligand_mol, pocket_center)
        
        with torch.no_grad():
            try:
                protein_pos, protein_feat = self._extract_protein_features(
                    protein_file, pocket_center
                )
                
                if len(protein_pos) == 0:
                    return self._heuristic_scoring(ligand_mol, pocket_center)
                
                complex_data = self.encoder.encode_complex(
                    ligand_mol, protein_pos, protein_feat, pocket_center
                )
                
                if complex_data is None:
                    return self._heuristic_scoring(ligand_mol, pocket_center)
                
                atom_features = complex_data['atom_features'].to(self.device)
                edge_index = complex_data['edge_index'].to(self.device)
                edge_features = complex_data['edge_features'].to(self.device)
                positions = complex_data['positions'].to(self.device)
                
                output = self.model(
                    atom_features, edge_index, edge_features, positions
                )
                
                return output.cpu().item()
                
            except Exception as e:
                print(f"Error in prediction: {e}")
                return self._heuristic_scoring(ligand_mol, pocket_center)
    
    def predict_batch(self, protein_file: str,
                      ligand_mols: List[Chem.Mol],
                      pocket_center: Tuple[float, float, float]) -> List[float]:
        """
        批量预测
        
        Args:
            protein_file: 蛋白PDB文件路径
            ligand_mols: 配体分子列表
            pocket_center: 口袋中心
            
        Returns:
            预测值列表
        """
        return [
            self.predict(protein_file, mol, pocket_center)
            for mol in ligand_mols
        ]


def predict(protein_file: str, 
            ligand_mol: Chem.Mol, 
            pocket_center: Tuple[float, float, float]) -> float:
    """
    便捷函数：预测结合亲和力
    
    Args:
        protein_file: 蛋白PDB文件路径
        ligand_mol: 配体分子对象
        pocket_center: 口袋中心坐标
        
    Returns:
        预测的结合亲和力
    """
    predictor = AffinityPredictor()
    return predictor.predict(protein_file, ligand_mol, pocket_center)


if __name__ == "__main__":
    import sys
    
    test_smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"
    mol = Chem.MolFromSmiles(test_smiles)
    
    if mol:
        mol = Chem.AddHs(mol)
        AllChem.EmbedMolecule(mol, randomSeed=42)
        AllChem.MMFFOptimizeMolecule(mol)
        mol = Chem.RemoveHs(mol)
    
    pocket_center = (0.0, 0.0, 0.0)
    
    print("Testing affinity predictor...")
    score = predict("protein.pdb", mol, pocket_center)
    print(f"Predicted affinity score: {score}")
