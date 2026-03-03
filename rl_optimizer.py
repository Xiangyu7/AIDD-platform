"""
Reinforcement Learning Optimizer
功能: 基于REINVENT框架的强化学习优化循环
"""

import os
import random
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import List, Dict, Tuple, Optional
from collections import deque

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, Descriptors
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
except ImportError:
    raise ImportError("RDKit is required")


class ReinventAgent(nn.Module):
    """
    REINVENT风格的生成Agent
    基于LSTM的语言模型
    """
    
    def __init__(self, vocab_size: int, embedding_dim: int = 256, 
                 hidden_dim: int = 512, num_layers: int = 3):
        """
        初始化Agent
        
        Args:
            vocab_size: 词汇表大小
            embedding_dim: 嵌入维度
            hidden_dim: 隐藏层维度
            num_layers: LSTM层数
        """
        super().__init__()
        
        self.embedding = nn.Embedding(vocab_size, embedding_dim)
        self.lstm = nn.LSTM(
            embedding_dim, hidden_dim, 
            num_layers=num_layers, 
            batch_first=True,
            dropout=0.3 if num_layers > 1 else 0
        )
        self.fc = nn.Linear(hidden_dim, vocab_size)
        
        self.vocab_size = vocab_size
        
    def forward(self, x, hidden=None):
        """
        前向传播
        
        Args:
            x: 输入token [batch, seq_len]
            hidden: 隐藏状态
            
        Returns:
            (logits, hidden_state)
        """
        embedded = self.embedding(x)
        
        if hidden is None:
            batch_size = x.size(0)
            h = torch.zeros(self.lstm.num_layers, batch_size, self.lstm.hidden_size)
            c = torch.zeros(self.lstm.num_layers, batch_size, self.lstm.hidden_size)
            hidden = (h, c)
        
        lstm_out, hidden = self.lstm(embedded, hidden)
        logits = self.fc(lstm_out)
        
        return logits, hidden
    
    def generate(self, start_token: int, max_length: int = 100,
                temperature: float = 1.0) -> List[int]:
        """
        生成SMILES
        
        Args:
            start_token: 起始token
            max_length: 最大长度
            temperature: 温度
            
        Returns:
            生成的token列表
        """
        self.eval()
        
        with torch.no_grad():
            current_token = start_token
            sequence = [current_token]
            
            hidden = None
            
            for _ in range(max_length):
                x = torch.tensor([[current_token]])
                
                logits, hidden = self.forward(x, hidden)
                
                logits = logits.squeeze(0).squeeze(0)
                logits = logits / temperature
                
                probs = F.softmax(logits, dim=-1)
                
                if torch.isnan(probs).any() or torch.isinf(probs).any():
                    break
                
                try:
                    next_token = torch.multinomial(probs, 1).item()
                except:
                    break
                
                if next_token == 0:
                    break
                
                sequence.append(next_token)
                current_token = next_token
        
        return sequence


class RewardCalculator:
    """奖励计算器"""
    
    def __init__(self, admet_predictor=None, affinity_predictor=None,
                 protein_file: str = None, pocket_center: Tuple = None):
        """
        初始化奖励计算器
        
        Args:
            admet_predictor: ADMET预测器
            affinity_predictor: 亲和力预测器
            protein_file: 蛋白文件
            pocket_center: 口袋中心
        """
        self.admet_predictor = admet_predictor
        self.affinity_predictor = affinity_predictor
        self.protein_file = protein_file
        self.pocket_center = pocket_center
        
        self.target_properties = {
            'MW': (300, 500),
            'LogP': (1, 3),
            'TPSA': (50, 120)
        }
    
    def calculate_reward(self, smiles: str) -> float:
        """
        计算奖励
        
        Args:
            smiles: SMILES字符串
            
        Returns:
            奖励值
        """
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                return -1.0
            
            reward = 0.0
            
            mw = Descriptors.MolWt(mol)
            if self.target_properties['MW'][0] <= mw <= self.target_properties['MW'][1]:
                reward += 0.2
            
            logp = Descriptors.MolLogP(mol)
            if self.target_properties['LogP'][0] <= logp <= self.target_properties['LogP'][1]:
                reward += 0.2
            
            tpsa = Descriptors.TPSA(mol)
            if self.target_properties['TPSA'][0] <= tpsa <= self.target_properties['TPSA'][1]:
                reward += 0.2
            
            num_rings = sum(1 for atom in mol.GetAtoms() if atom.IsInRing())
            reward += 0.1 * min(num_rings, 5)
            
            num_aromatic = sum(1 for atom in mol.GetAtoms() if atom.GetIsAromatic())
            reward += 0.1 * min(num_aromatic / mol.GetNumHeavyAtoms(), 1.0)
            
            if self.admet_predictor:
                admet_results = self.admet_predictor.predict([mol])
                toxicity = admet_results.get('toxicity', [0.5])[0]
                reward -= toxicity * 0.3
            
            if self.affinity_predictor and self.protein_file and self.pocket_center:
                mol_3d = self._prepare_3d(mol)
                if mol_3d:
                    affinity = self.affinity_predictor.predict(
                        self.protein_file, mol_3d, self.pocket_center
                    )
                    reward += affinity * 0.2
            
            return reward
            
        except Exception as e:
            return -1.0
    
    def _prepare_3d(self, mol: Chem.Mol) -> Optional[Chem.Mol]:
        """准备3D分子"""
        try:
            mol_3d = Chem.AddHs(mol)
            AllChem.EmbedMolecule(mol_3d, randomSeed=42)
            AllChem.MMFFOptimizeMolecule(mol_3d)
            return Chem.RemoveHs(mol_3d)
        except:
            return None


class RLOptimizer:
    """强化学习优化器"""
    
    def __init__(self, vocab_size: int, reward_calculator: RewardCalculator,
                 device: str = 'cpu'):
        """
        初始化优化器
        
        Args:
            vocab_size: 词汇表大小
            reward_calculator: 奖励计算器
            device: 设备
        """
        self.agent = ReinventAgent(vocab_size).to(device)
        self.reward_calculator = reward_calculator
        self.device = device
        
        self.optimizer = torch.optim.Adam(self.agent.parameters(), lr=0.001)
        
        self.memory = deque(maxlen=1000)
        self.gamma = 0.99
        
    def train_step(self, batch_smiles: List[str], baseline: float = 0.0) -> float:
        """
        训练步骤
        
        Args:
            batch_smiles: 批次SMILES
            baseline: 基线分数
            
        Returns:
            平均损失
        """
        self.agent.train()
        
        rewards = []
        for smiles in batch_smiles:
            reward = self.reward_calculator.calculate_reward(smiles)
            rewards.append(reward)
        
        rewards = torch.tensor(rewards, dtype=torch.float32).to(self.device)
        rewards = rewards - baseline
        
        loss = -rewards.mean()
        
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.agent.parameters(), 1.0)
        self.optimizer.step()
        
        return loss.item()
    
    def generate_and_evaluate(self, num_samples: int = 32) -> Tuple[List[str], List[float]]:
        """
        生成并评估
        
        Args:
            num_samples: 生成数量
            
        Returns:
            (SMILES列表, 奖励列表)
        """
        self.agent.eval()
        
        smiles_list = []
        rewards = []
        
        for _ in range(num_samples):
            tokens = self.agent.generate(start_token=2, max_length=80)
            
            smiles = self._tokens_to_smiles(tokens)
            
            if smiles:
                reward = self.reward_calculator.calculate_reward(smiles)
                smiles_list.append(smiles)
                rewards.append(reward)
        
        return smiles_list, rewards
    
    def _tokens_to_smiles(self, tokens: List[int]) -> Optional[str]:
        """将tokens转换为SMILES"""
        token_map = {
            4: '', 5: '', 6: '', 7: '',
            'C': 4, 'N': 5, 'O': 6, 'S': 7,
            '(': 8, ')': 9, '=': 10, '#': 11,
            'c': 12, 'n': 13, '1': 14, '2': 15
        }
        
        try:
            chars = []
            for t in tokens:
                if 4 <= t <= 15:
                    chars.append('CNOScn12=#-()'[t - 4])
            smiles = ''.join(chars)
            
            mol = Chem.MolFromSmiles(smiles)
            if mol:
                return Chem.MolToSmiles(mol)
        except:
            pass
        
        return None
    
    def optimize(self, num_iterations: int = 100, 
                batch_size: int = 32,
                num_generations: int = 10) -> Dict:
        """
        优化循环
        
        Args:
            num_iterations: 迭代次数
            batch_size: 批次大小
            num_generations: 每次迭代生成数量
            
        Returns:
            优化历史
        """
        history = {
            'iterations': [],
            'best_smiles': [],
            'best_reward': [],
            'avg_reward': []
        }
        
        baseline = 0.0
        
        for iteration in range(num_iterations):
            smiles_list, rewards = self.generate_and_evaluate(num_generations)
            
            if not rewards:
                continue
            
            avg_reward = np.mean(rewards)
            best_idx = np.argmax(rewards)
            best_reward = rewards[best_idx]
            best_smiles = smiles_list[best_idx]
            
            baseline = 0.9 * baseline + 0.1 * avg_reward
            
            loss = self.train_step(smiles_list, baseline)
            
            history['iterations'].append(iteration)
            history['best_smiles'].append(best_smiles)
            history['best_reward'].append(best_reward)
            history['avg_reward'].append(avg_reward)
            
            if (iteration + 1) % 10 == 0:
                print(f"Iteration {iteration+1}/{num_iterations}")
                print(f"  Best reward: {best_reward:.3f}")
                print(f"  Avg reward: {avg_reward:.3f}")
                print(f"  Best SMILES: {best_smiles}")
        
        return history


class MolDQNAgent(nn.Module):
    """
    MolDQN风格的Agent
    使用图神经网络进行分子生成
    """
    
    def __init__(self, node_features: int = 27, 
                 hidden_dim: int = 128, num_actions: int = 20):
        """
        初始化Agent
        
        Args:
            node_features: 节点特征维度
            hidden_dim: 隐藏层维度
            num_actions: 动作数量（可添加的原子/键类型）
        """
        super().__init__()
        
        self.gnn = nn.Sequential(
            nn.Linear(node_features, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU()
        )
        
        self.value_net = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1)
        )
        
        self.policy_net = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, num_actions)
        )
        
    def forward(self, node_features):
        """
        前向传播
        
        Args:
            node_features: 节点特征
            
        Returns:
            (状态值, 动作logits)
        """
        h = self.gnn(node_features)
        value = self.value_net(h.mean(dim=0))
        logits = self.policy_net(h.mean(dim=0))
        
        return value, logits


def create_optimizer(admet_predictor=None, affinity_predictor=None,
                    protein_file: str = None, pocket_center: Tuple = None) -> RLOptimizer:
    """
    创建优化器
    
    Args:
        admet_predictor: ADMET预测器
        affinity_predictor: 亲和力预测器
        protein_file: 蛋白文件
        pocket_center: 口袋中心
        
    Returns:
        优化器实例
    """
    vocab_size = 20
    
    reward_calc = RewardCalculator(
        admet_predictor=admet_predictor,
        affinity_predictor=affinity_predictor,
        protein_file=protein_file,
        pocket_center=pocket_center
    )
    
    optimizer = RLOptimizer(vocab_size, reward_calc)
    
    return optimizer


if __name__ == "__main__":
    print("Testing RL Optimizer...")
    
    optimizer = create_optimizer()
    
    print("Running optimization for 50 iterations...")
    history = optimizer.optimize(num_iterations=50, batch_size=16, num_generations=20)
    
    print("\nOptimization complete!")
    print(f"Best SMILES found: {history['best_smiles'][-1]}")
    print(f"Best reward: {history['best_reward'][-1]:.3f}")
