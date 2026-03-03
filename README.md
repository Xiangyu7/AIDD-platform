# AIDD-Advanced 基因药物定制系统

## 项目概述

本项目实现了一个"基因型-药物结构"端到端定制平台。

### 核心架构

```
输入(患者基因序列 + 现有药物)
    ↓
[阶段1] AlphaGenome → 分析全序列，找出致病基因
    ↓
[阶段2] AlphaFold → 生成突变蛋白3D结构
    ↓
[阶段3] 药物优化器 → 反复改造药物分子
    ↓
输出: 定制化药物 + 药物-基因数据
```

### 技术栈

| 模块 | 技术 | 状态 | 说明 |
|------|------|------|------|
| **前端** | React + Material UI | ✅ 完成 | Vite构建 |
| **后端API** | FastAPI | ✅ 完成 | 端口8004 |
| **AlphaGenome** | API集成 | ⚠️ 部分 | 基因功能分析 |
| **AlphaFold** | WSL本地 + UniProt | ⚠️ 部分 | 蛋白结构预测 |
| **Diffusion模型** | PyTorch | ⚠️ 加载但无权重 | 分子生成 |
| **SMILES生成器** | Transformer | ⚠️ 规则模式 | 分子生成 |
| **VINA对接** | Python | ⚠️ 模拟模式 | 结合能预测 |
| **ADMET评估** | PyTorch Geometric | ⚠️ 模拟模式 | 药代动力学 |

### 快速启动

```powershell
# 启动服务
cd G:\AIDD-advanced
powershell -ExecutionPolicy Bypass -File "启动服务v2.ps1"
```

访问: http://localhost:8004

### 测试数据

测试基因序列文件位于: `G:\AIDD-advanced\test_data\`
- EGFR_exon.fasta
- KRAS_exon.fasta
- ALK_exon.fasta
- BRAF_exon.fasta

### 工作流程

1. **选择输入模式**:
   - 模式A: 选择已知基因 (EGFR, KRAS, ALK, BRAF等)
   - 模式B: 上传基因序列文件 (FASTA/VCF格式)

2. **选择种子药物**:
   - 奥希替尼 (Osimertinib) - EGFR
   - 吉非替尼 (Gefitinib) - EGFR
   - 阿来替尼 (Alectinib) - ALK
   - 维莫罗非尼 (Vemurafenib) - BRAF
   - 克唑替尼 (Crizotinib) - ALK/ROS1

3. **执行定制流程**:
   - 阶段1: 基因分析 (AlphaGenome)
   - 阶段2: 蛋白结构 (AlphaFold)
   - 阶段3: 药物优化 (Diffusion + ADMET)

### 目录结构

```
G:\AIDD-advanced\
├── services/
│   ├── service_orchestration.py   # 主API服务
│   ├── service_drug_engine.py      # 药物生成引擎
│   └── service_alphagenome.py     # AlphaGenome集成
├── webapp/                         # 前端
│   ├── src/
│   │   └── pages/GeneDrugPage.tsx # 基因药物定制页面
│   └── dist/                       # 构建输出
├── test_data/                      # 测试数据
├── alphafold_predict.py            # AlphaFold本地预测
├── diffusion_generator.py           # Diffusion分子生成
├── smiles_generator.py             # SMILES生成
├── vina_affinity_predictor.py      # VINA对接
├── admet_predictor.py              # ADMET评估
└── 启动服务v2.ps1                  # 启动脚本
```

### 已知问题与限制

1. **AlphaFold本地**: 需要在WSL中正确配置模型权重，否则会fallback到UniProt序列
2. **Diffusion模型**: 需要训练好的模型权重文件(.pt)
3. **ADMET**: PyTorch Geometric未安装，使用模拟模式
4. **VINA**: 需要AutoDock Vina可执行文件在PATH中

### 扩展建议

1. **添加真实模型权重**: 下载Diffusion/AlphaFold模型文件
2. **本地AlphaGenome**: 部署AlphaGenome模型到WSL
3. **数据库存储**: 添加MongoDB存储药物-基因配对数据
4. **批量生成**: 实现海量数据生成用于训练端到端模型
