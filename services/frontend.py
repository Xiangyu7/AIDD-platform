"""
AIDD平台前端页面
提供Web界面而非JSON输出
"""

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import os

HTML_CONTENT = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AIDD - AI驱动药物发现平台</title>
    <script src="https://cdn.jsdelivr.net/npm/axios/dist/axios.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: 'Segoe UI', system-ui, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            color: #fff;
        }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        
        header {
            background: rgba(255,255,255,0.05);
            padding: 20px 40px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }
        .logo { font-size: 28px; font-weight: bold; color: #00d4ff; }
        .logo span { color: #ff6b6b; }
        
        .status-bar {
            display: flex;
            gap: 20px;
            padding: 15px 40px;
            background: rgba(0,0,0,0.2);
        }
        .status-item {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 14px;
        }
        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: #4ade80;
        }
        .status-dot.inactive { background: #ef4444; }
        
        .main-content {
            display: grid;
            grid-template-columns: 300px 1fr;
            gap: 20px;
            padding: 20px;
        }
        
        .sidebar {
            background: rgba(255,255,255,0.05);
            border-radius: 12px;
            padding: 20px;
        }
        .nav-item {
            padding: 12px 16px;
            border-radius: 8px;
            cursor: pointer;
            margin-bottom: 8px;
            transition: all 0.3s;
        }
        .nav-item:hover { background: rgba(255,255,255,0.1); }
        .nav-item.active { background: #00d4ff; color: #000; }
        
        .content-area {
            background: rgba(255,255,255,0.05);
            border-radius: 12px;
            padding: 30px;
        }
        
        .section-title {
            font-size: 24px;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #00d4ff;
        }
        
        .form-group { margin-bottom: 20px; }
        .form-group label {
            display: block;
            margin-bottom: 8px;
            font-weight: 500;
        }
        .form-group input, .form-group textarea, .form-group select {
            width: 100%;
            padding: 12px;
            border: 1px solid rgba(255,255,255,0.2);
            border-radius: 8px;
            background: rgba(0,0,0,0.3);
            color: #fff;
            font-size: 14px;
        }
        .form-group textarea { min-height: 150px; font-family: monospace; }
        
        .btn {
            padding: 12px 24px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
            font-weight: 500;
            transition: all 0.3s;
        }
        .btn-primary { background: #00d4ff; color: #000; }
        .btn-primary:hover { background: #00b8e6; }
        .btn-secondary { background: rgba(255,255,255,0.1); color: #fff; }
        .btn-secondary:hover { background: rgba(255,255,255,0.2); }
        
        .results-panel {
            margin-top: 30px;
            padding: 20px;
            background: rgba(0,0,0,0.3);
            border-radius: 8px;
        }
        
        .gene-card {
            background: rgba(255,255,255,0.05);
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 15px;
        }
        .gene-card h4 { color: #00d4ff; margin-bottom: 10px; }
        .gene-info { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
        .gene-info-item { font-size: 13px; }
        .gene-info-item span { color: #888; }
        
        .drug-card {
            background: rgba(255,255,255,0.05);
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 15px;
        }
        .drug-card h4 { color: #4ade80; margin-bottom: 10px; }
        .drug-scores { display: flex; gap: 20px; margin-top: 10px; }
        .score-item { text-align: center; }
        .score-value { font-size: 24px; font-weight: bold; }
        .score-label { font-size: 12px; color: #888; }
        
        .loading {
            display: none;
            text-align: center;
            padding: 40px;
        }
        .spinner {
            width: 50px;
            height: 50px;
            border: 3px solid rgba(255,255,255,0.1);
            border-top-color: #00d4ff;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 20px;
        }
        @keyframes spin { to { transform: rotate(360deg); } }
        
        .tabs {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }
        .tab {
            padding: 10px 20px;
            background: rgba(255,255,255,0.05);
            border-radius: 8px;
            cursor: pointer;
        }
        .tab.active { background: #00d4ff; color: #000; }
        
        .molecule-viewer {
            background: #000;
            border-radius: 8px;
            height: 400px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #666;
        }
        
        .admet-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
        }
        .admet-item {
            background: rgba(255,255,255,0.05);
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }
        .admet-value { font-size: 20px; font-weight: bold; color: #00d4ff; }
        .admet-label { font-size: 12px; color: #888; margin-top: 5px; }
        
        .hidden { display: none; }
        
        footer {
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 12px;
        }
    </style>
</head>
<body>
    <header>
        <div class="logo">AIDD<span>Platform</span></div>
        <div style="display:flex; gap:20px;">
            <a href="/docs" style="color:#fff; text-decoration:none;">API文档</a>
            <a href="/health" style="color:#fff; text-decoration:none;">系统状态</a>
        </div>
    </header>
    
    <div class="status-bar" id="statusBar">
        <div class="status-item"><div class="status-dot" id="statusRDKit"></div>RDKit</div>
        <div class="status-item"><div class="status-dot" id="statusAlphaFold"></div>AlphaFold</div>
        <div class="status-item"><div class="status-dot" id="statusVINA"></div>VINA</div>
        <div class="status-item"><div class="status-dot" id="statusADMET"></div>ADMET</div>
        <div class="status-item"><div class="status-dot" id="statusSchrodinger"></div>薛定谔</div>
    </div>
    
    <div class="container main-content">
        <div class="sidebar">
            <div class="nav-item active" onclick="showSection('precision')">🎯 精准医疗</div>
            <div class="nav-item" onclick="showSection('gene')">🧬 基因分析</div>
            <div class="nav-item" onclick="showSection('protein')">🔬 蛋白质结构</div>
            <div class="nav-item" onclick="showSection('drug')">💊 药物生成</div>
            <div class="nav-item" onclick="showSection('docking')">🔗 分子对接</div>
            <div class="nav-item" onclick="showSection('admet')">📊 ADMET预测</div>
            <div class="nav-item" onclick="showSection('pipeline')">⚡ 完整流程</div>
        </div>
        
        <div class="content-area">
            <!-- 精准医疗 -->
            <div id="section-precision" class="section">
                <h2 class="section-title">🎯 精准医疗分析</h2>
                <p style="color:#888;margin-bottom:20px;">
                    基于患者基因突变，预测突变蛋白结构，对比野生型，推荐针对性药物
                </p>
                
                <div class="form-group">
                    <label>目标基因</label>
                    <select id="precisionGene">
                        <option value="EGFR">EGFR - 表皮生长因子受体 (肺癌)</option>
                        <option value="KRAS">KRAS - GTP酶KRas (多种癌症)</option>
                        <option value="TP53">TP53 - 肿瘤蛋白p53 (多种癌症)</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label>已知突变 (可选，留空自动检测)</label>
                    <div id="mutationList" style="margin-top:10px;"></div>
                    <button class="btn btn-secondary" onclick="loadMutations()" style="margin-top:10px;">加载已知突变</button>
                </div>
                
                <div class="form-group">
                    <label>自定义突变</label>
                    <div style="display:flex;gap:10px;margin-bottom:10px;">
                        <input type="text" id="customMutationPos" placeholder="位置 (如: 858)" style="width:100px;">
                        <input type="text" id="customMutationWT" placeholder="野生型 (如: L)" style="width:80px;">
                        <input type="text" id="customMutationMT" placeholder="突变型 (如: R)" style="width:80px;">
                        <button class="btn btn-secondary" onclick="addCustomMutation()">添加</button>
                    </div>
                    <div id="selectedMutations" style="margin-top:10px;"></div>
                </div>
                
                <div class="form-group" style="background:rgba(0,0,0,0.2);padding:15px;border-radius:8px;margin-top:20px;">
                    <div style="display:flex;justify-content:space-between;align-items:center;cursor:pointer;" onclick="toggleDesignParams()">
                        <label style="margin:0;">⚙️ 药物设计参数约束 (可选)</label>
                        <span id="paramsToggleIcon" style="font-size:20px;">▼</span>
                    </div>
                    <div id="designParamsPanel" style="display:none;margin-top:15px;">
                        <p style="color:#888;font-size:12px;margin-bottom:15px;">
                            设置药物设计的约束条件。如果生成的分子不满足条件，系统将自动迭代优化。
                        </p>
                        
                        <div style="display:grid;grid-template-columns:1fr 1fr;gap:15px;">
                            <div>
                                <label style="font-size:12px;">最低QED (类药性)</label>
                                <input type="number" id="minQED" value="0.5" min="0" max="1" step="0.1" style="width:100%;">
                            </div>
                            <div>
                                <label style="font-size:12px;">最高毒性风险</label>
                                <input type="number" id="maxToxicity" value="0.3" min="0" max="1" step="0.1" style="width:100%;">
                            </div>
                            <div>
                                <label style="font-size:12px;">最低溶解度 (logS)</label>
                                <input type="number" id="minSolubility" value="-5" step="0.5" style="width:100%;">
                            </div>
                            <div>
                                <label style="font-size:12px;">脂溶性范围 (LogP)</label>
                                <div style="display:flex;gap:5px;">
                                    <input type="number" id="minLogP" value="0" step="0.5" placeholder="最小" style="width:50%;">
                                    <span style="line-height:38px;">~</span>
                                    <input type="number" id="maxLogP" value="5" step="0.5" placeholder="最大" style="width:50%;">
                                </div>
                            </div>
                            <div>
                                <label style="font-size:12px;">分子量范围 (Da)</label>
                                <div style="display:flex;gap:5px;">
                                    <input type="number" id="minMW" value="200" step="50" placeholder="最小" style="width:50%;">
                                    <span style="line-height:38px;">~</span>
                                    <input type="number" id="maxMW" value="600" step="50" placeholder="最大" style="width:50%;">
                                </div>
                            </div>
                            <div>
                                <label style="font-size:12px;">最大结合能 (kcal/mol)</label>
                                <input type="number" id="maxBindingEnergy" value="-7" step="0.5" style="width:100%;">
                            </div>
                        </div>
                        
                        <div style="margin-top:15px;">
                            <label style="font-size:12px;">
                                <input type="checkbox" id="checkPAINS" checked> 检测PAINS警报结构
                            </label>
                            <label style="font-size:12px;margin-left:15px;">
                                <input type="checkbox" id="checkToxicophores" checked> 检测毒性基团
                            </label>
                            <label style="font-size:12px;margin-left:15px;">
                                <input type="checkbox" id="checkHERG" checked> 检测hERG心脏毒性风险
                            </label>
                        </div>
                        
                        <div style="margin-top:15px;">
                            <label style="font-size:12px;">最大迭代次数</label>
                            <input type="number" id="maxIterations" value="5" min="1" max="20" style="width:100px;">
                            <span style="color:#888;font-size:11px;margin-left:10px;">不满足条件时重新生成的最大次数</span>
                        </div>
                        
                        <button class="btn btn-secondary" onclick="resetDesignParams()" style="margin-top:10px;">重置为默认值</button>
                    </div>
                </div>
                
                <button class="btn btn-primary" onclick="runPrecisionAnalysis()" style="margin-top:20px;">开始精准医疗分析</button>
                
                <div class="loading" id="precisionLoading">
                    <div class="spinner"></div>
                    <p>正在分析...</p>
                    <p id="precisionProgress"></p>
                </div>
                
                <div class="results-panel hidden" id="precisionResults">
                    <h3>分析结果</h3>
                    <div id="precisionResultContent"></div>
                </div>
            </div>
            
            <!-- 基因分析 -->
            <div id="section-gene" class="section">
                <h2 class="section-title">🧬 基因分析</h2>
                <div class="form-group">
                    <label>选择目标基因</label>
                    <select id="geneSelect">
                        <option value="EGFR">EGFR - 表皮生长因子受体</option>
                        <option value="KRAS">KRAS - GTP酶KRas</option>
                        <option value="ALK">ALK - 间变性淋巴瘤激酶</option>
                        <option value="BRAF">BRAF - 丝氨酸/苏氨酸激酶</option>
                        <option value="MET">MET - 肝细胞生长因子受体</option>
                        <option value="HER2">HER2 - 人表皮生长因子受体2</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>DNA序列 (可选)</label>
                    <textarea id="dnaSequence" placeholder="输入DNA序列进行分析..."></textarea>
                </div>
                <button class="btn btn-primary" onclick="analyzeGene()">分析基因</button>
                
                <div class="loading" id="geneLoading">
                    <div class="spinner"></div>
                    <p>正在分析基因...</p>
                </div>
                
                <div class="results-panel hidden" id="geneResults">
                    <h3>分析结果</h3>
                    <div id="geneResultContent"></div>
                </div>
            </div>
            
            <!-- 蛋白质结构 -->
            <div id="section-protein" class="section hidden">
                <h2 class="section-title">🔬 蛋白质结构预测</h2>
                <div class="tabs">
                    <div class="tab active" onclick="switchProteinTab('alphafold')">AlphaFold DB</div>
                    <div class="tab" onclick="switchProteinTab('local')">本地AlphaFold3</div>
                </div>
                
                <div id="protein-alphafold">
                    <div class="form-group">
                        <label>UniProt ID 或 基因名</label>
                        <input type="text" id="uniprotId" placeholder="例如: P00533 或 EGFR">
                    </div>
                    <button class="btn btn-primary" onclick="fetchStructure()">获取结构</button>
                </div>
                
                <div id="protein-local" class="hidden">
                    <div class="form-group">
                        <label>氨基酸序列</label>
                        <textarea id="proteinSequence" placeholder="输入氨基酸序列..."></textarea>
                    </div>
                    <button class="btn btn-primary" onclick="predictLocal()">本地预测</button>
                </div>
                
                <div class="loading" id="proteinLoading">
                    <div class="spinner"></div>
                    <p>正在获取/预测结构...</p>
                </div>
                
                <div class="results-panel hidden" id="proteinResults">
                    <h3>结构信息</h3>
                    <div class="molecule-viewer" id="structureViewer">3D结构查看器</div>
                    <div id="proteinInfo"></div>
                </div>
            </div>
            
            <!-- 药物生成 -->
            <div id="section-drug" class="section hidden">
                <h2 class="section-title">💊 药物生成与优化</h2>
                <div class="form-group">
                    <label>目标基因</label>
                    <select id="drugGeneTarget">
                        <option value="EGFR">EGFR</option>
                        <option value="KRAS">KRAS</option>
                        <option value="ALK">ALK</option>
                        <option value="BRAF">BRAF</option>
                    </select>
                </div>
                <div class="form-group">
                    <label>种子药物SMILES (可选)</label>
                    <input type="text" id="seedSmiles" placeholder="留空则使用已知药物">
                </div>
                <div class="form-group">
                    <label>生成数量</label>
                    <input type="number" id="numCandidates" value="10" min="1" max="100">
                </div>
                <button class="btn btn-primary" onclick="generateDrugs()">生成候选药物</button>
                
                <div class="loading" id="drugLoading">
                    <div class="spinner"></div>
                    <p>正在生成和评估候选药物...</p>
                </div>
                
                <div class="results-panel hidden" id="drugResults">
                    <h3>候选药物</h3>
                    <div id="drugCandidates"></div>
                </div>
            </div>
            
            <!-- 分子对接 -->
            <div id="section-docking" class="section hidden">
                <h2 class="section-title">🔗 分子对接</h2>
                <div class="tabs">
                    <div class="tab active" onclick="switchDockingTab('vina')">AutoDock Vina</div>
                    <div class="tab" onclick="switchDockingTab('schrodinger')">薛定谔 Glide</div>
                </div>
                
                <div id="docking-vina">
                    <div class="form-group">
                        <label>受体PDB内容</label>
                        <textarea id="vinaReceptor" placeholder="粘贴PDB内容..."></textarea>
                    </div>
                    <div class="form-group">
                        <label>配体SMILES</label>
                        <input type="text" id="vinaLigand" placeholder="输入SMILES...">
                    </div>
                    <button class="btn btn-primary" onclick="runVina()">运行VINA对接</button>
                </div>
                
                <div id="docking-schrodinger" class="hidden">
                    <div class="form-group">
                        <label>受体PDB文件路径</label>
                        <input type="text" id="schrodingerReceptor" placeholder="D:\\path\\to\\receptor.pdb">
                    </div>
                    <div class="form-group">
                        <label>配体SMILES</label>
                        <input type="text" id="schrodingerLigand" placeholder="输入SMILES...">
                    </div>
                    <button class="btn btn-primary" onclick="runSchrodinger()">运行Glide对接</button>
                </div>
                
                <div class="loading" id="dockingLoading">
                    <div class="spinner"></div>
                    <p>正在进行分子对接...</p>
                </div>
                
                <div class="results-panel hidden" id="dockingResults">
                    <h3>对接结果</h3>
                    <div id="dockingResultContent"></div>
                </div>
            </div>
            
            <!-- ADMET预测 -->
            <div id="section-admet" class="section hidden">
                <h2 class="section-title">📊 ADMET预测</h2>
                <div class="form-group">
                    <label>分子SMILES</label>
                    <textarea id="admetSmiles" placeholder="输入一个或多个SMILES，每行一个"></textarea>
                </div>
                <button class="btn btn-primary" onclick="predictADMET()">预测ADMET</button>
                
                <div class="loading" id="admetLoading">
                    <div class="spinner"></div>
                    <p>正在进行ADMET预测...</p>
                </div>
                
                <div class="results-panel hidden" id="admetResults">
                    <h3>ADMET结果</h3>
                    <div id="admetResultContent"></div>
                </div>
            </div>
            
            <!-- 完整流程 -->
            <div id="section-pipeline" class="section hidden">
                <h2 class="section-title">⚡ 完整药物发现流程</h2>
                <div class="form-group">
                    <label>目标基因</label>
                    <select id="pipelineGene">
                        <option value="EGFR">EGFR</option>
                        <option value="KRAS">KRAS</option>
                        <option value="ALK">ALK</option>
                        <option value="BRAF">BRAF</option>
                    </select>
                </div>
                <button class="btn btn-primary" onclick="runPipeline()">运行完整流程</button>
                
                <div class="loading" id="pipelineLoading">
                    <div class="spinner"></div>
                    <p>正在运行完整流程...</p>
                    <p id="pipelineProgress"></p>
                </div>
                
                <div class="results-panel hidden" id="pipelineResults">
                    <h3>流程结果</h3>
                    <div id="pipelineResultContent"></div>
                </div>
            </div>
        </div>
    </div>
    
    <footer>
        AIDD Platform v2.0 - AI驱动药物发现平台 | 真实计算版本
    </footer>
    
    <script>
        // 初始化状态检查
        async function checkStatus() {
            try {
                const res = await axios.get('/health');
                const data = res.data.services;
                
                document.getElementById('statusRDKit').classList.toggle('inactive', data.rdkit !== 'available');
                document.getElementById('statusAlphaFold').classList.toggle('inactive', !data.alphafold);
                document.getElementById('statusVINA').classList.toggle('inactive', data.vina === 'not_available');
                document.getElementById('statusADMET').classList.toggle('inactive', !data.admet);
            } catch (e) {
                console.error('Status check failed:', e);
            }
        }
        
        // 切换页面
        function showSection(name) {
            document.querySelectorAll('.section').forEach(s => s.classList.add('hidden'));
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            document.getElementById('section-' + name).classList.remove('hidden');
            event.target.classList.add('active');
        }
        
        // 基因分析
        async function analyzeGene() {
            const gene = document.getElementById('geneSelect').value;
            const dna = document.getElementById('dnaSequence').value;
            
            document.getElementById('geneLoading').classList.remove('hidden');
            document.getElementById('geneResults').classList.add('hidden');
            
            try {
                const res = await axios.get(`/alphagenome/gene/${gene}`);
                const data = res.data;
                
                let html = `<div class="gene-card">
                    <h4>${gene}</h4>
                    <div class="gene-info">
                        <div class="gene-info-item"><span>UniProt:</span> ${data.database_info?.uniprot_id || 'N/A'}</div>
                        <div class="gene-info-item"><span>描述:</span> ${data.database_info?.description || 'N/A'}</div>
                        <div class="gene-info-item"><span>通路:</span> ${data.database_info?.pathway || 'N/A'}</div>
                        <div class="gene-info-item"><span>已知药物:</span> ${data.database_info?.drug_targets?.join(', ') || 'N/A'}</div>
                    </div>
                </div>`;
                
                document.getElementById('geneResultContent').innerHTML = html;
                document.getElementById('geneResults').classList.remove('hidden');
            } catch (e) {
                document.getElementById('geneResultContent').innerHTML = '<p style="color:red">分析失败: ' + e.message + '</p>';
                document.getElementById('geneResults').classList.remove('hidden');
            }
            
            document.getElementById('geneLoading').classList.add('hidden');
        }
        
        // 获取结构
        async function fetchStructure() {
            const id = document.getElementById('uniprotId').value;
            
            document.getElementById('proteinLoading').classList.remove('hidden');
            document.getElementById('proteinResults').classList.add('hidden');
            
            try {
                const res = await axios.get(`/alphafold/structure/${id}`);
                const data = res.data;
                
                let html = `<div class="gene-card">
                    <h4>${data.uniprot_id || id}</h4>
                    <div class="gene-info">
                        <div class="gene-info-item"><span>蛋白名:</span> ${data.protein_info?.protein_name || 'N/A'}</div>
                        <div class="gene-info-item"><span>序列长度:</span> ${data.protein_info?.sequence_length || 'N/A'}</div>
                        <div class="gene-info-item"><span>置信度:</span> ${data.confidence_scores?.mean_plddt || 'N/A'}</div>
                        <div class="gene-info-item"><span>来源:</span> ${data.source || 'N/A'}</div>
                    </div>
                </div>`;
                
                document.getElementById('proteinInfo').innerHTML = html;
                document.getElementById('proteinResults').classList.remove('hidden');
            } catch (e) {
                document.getElementById('proteinInfo').innerHTML = '<p style="color:red">获取失败: ' + e.message + '</p>';
                document.getElementById('proteinResults').classList.remove('hidden');
            }
            
            document.getElementById('proteinLoading').classList.add('hidden');
        }
        
        // 药物生成
        async function generateDrugs() {
            const gene = document.getElementById('drugGeneTarget').value;
            const seed = document.getElementById('seedSmiles').value;
            const num = parseInt(document.getElementById('numCandidates').value);
            
            document.getElementById('drugLoading').classList.remove('hidden');
            document.getElementById('drugResults').classList.add('hidden');
            
            try {
                const res = await axios.post('/drug_engine/generate', {
                    gene_name: gene,
                    seed_smiles: seed || undefined,
                    num_samples: num
                });
                const data = res.data;
                
                let html = '';
                data.top_candidates?.forEach((c, i) => {
                    html += `<div class="drug-card">
                        <h4>候选 #${i+1}</h4>
                        <p style="font-family:monospace;font-size:12px;word-break:break-all;">${c.smiles}</p>
                        <div class="drug-scores">
                            <div class="score-item">
                                <div class="score-value">${c.predicted_affinity?.toFixed(2) || 'N/A'}</div>
                                <div class="score-label">亲和力 (kcal/mol)</div>
                            </div>
                            <div class="score-item">
                                <div class="score-value">${c.qed_score?.toFixed(3) || 'N/A'}</div>
                                <div class="score-label">QED</div>
                            </div>
                            <div class="score-item">
                                <div class="score-value">${(c.toxicity * 100)?.toFixed(0) || 'N/A'}%</div>
                                <div class="score-label">毒性风险</div>
                            </div>
                            <div class="score-item">
                                <div class="score-value">${c.overall_score?.toFixed(3) || 'N/A'}</div>
                                <div class="score-label">综合评分</div>
                            </div>
                        </div>
                    </div>`;
                });
                
                document.getElementById('drugCandidates').innerHTML = html;
                document.getElementById('drugResults').classList.remove('hidden');
            } catch (e) {
                document.getElementById('drugCandidates').innerHTML = '<p style="color:red">生成失败: ' + e.message + '</p>';
                document.getElementById('drugResults').classList.remove('hidden');
            }
            
            document.getElementById('drugLoading').classList.add('hidden');
        }
        
        // ADMET预测
        async function predictADMET() {
            const smiles = document.getElementById('admetSmiles').value;
            const smilesList = smiles.split('\\n').filter(s => s.trim());
            
            document.getElementById('admetLoading').classList.remove('hidden');
            document.getElementById('admetResults').classList.add('hidden');
            
            try {
                const res = await axios.post('/drug_engine/test', { smiles: smilesList[0] });
                const data = res.data;
                const admet = data.admet_prediction || {};
                
                let html = `<div class="admet-grid">
                    <div class="admet-item">
                        <div class="admet-value">${admet.qed?.toFixed(3) || 'N/A'}</div>
                        <div class="admet-label">QED</div>
                    </div>
                    <div class="admet-item">
                        <div class="admet-value">${admet.solubility?.toFixed(2) || 'N/A'}</div>
                        <div class="admet-label">溶解度 (logS)</div>
                    </div>
                    <div class="admet-item">
                        <div class="admet-value">${admet.lipophilicity?.toFixed(2) || 'N/A'}</div>
                        <div class="admet-label">脂溶性 (LogP)</div>
                    </div>
                    <div class="admet-item">
                        <div class="admet-value">${(admet.toxicity * 100)?.toFixed(0) || 'N/A'}%</div>
                        <div class="admet-label">毒性风险</div>
                    </div>
                </div>`;
                
                document.getElementById('admetResultContent').innerHTML = html;
                document.getElementById('admetResults').classList.remove('hidden');
            } catch (e) {
                document.getElementById('admetResultContent').innerHTML = '<p style="color:red">预测失败: ' + e.message + '</p>';
                document.getElementById('admetResults').classList.remove('hidden');
            }
            
            document.getElementById('admetLoading').classList.add('hidden');
        }
        
        // 完整流程
        async function runPipeline() {
            const gene = document.getElementById('pipelineGene').value;
            
            document.getElementById('pipelineLoading').classList.remove('hidden');
            document.getElementById('pipelineResults').classList.add('hidden');
            document.getElementById('pipelineProgress').textContent = '启动流程...';
            
            try {
                const res = await axios.post('/orchestration/full_pipeline', {
                    gene_name: gene,
                    num_candidates: 5
                });
                const jobId = res.data.job_id;
                
                document.getElementById('pipelineProgress').textContent = '任务已启动: ' + jobId;
                
                // 轮询状态
                let completed = false;
                while (!completed) {
                    await new Promise(r => setTimeout(r, 2000));
                    const statusRes = await axios.get(`/orchestration/status/${jobId}`);
                    const status = statusRes.data;
                    
                    document.getElementById('pipelineProgress').textContent = 
                        `阶段: ${status.stage || '处理中'} - 进度: ${status.progress || 0}%`;
                    
                    if (status.status === 'completed') {
                        completed = true;
                        const resultRes = await axios.get(`/orchestration/result/${jobId}`);
                        const result = resultRes.data;
                        
                        let html = `<div class="gene-card">
                            <h4>流程完成</h4>
                            <p>耗时: ${result.elapsed?.toFixed(2) || 'N/A'}秒</p>
                        </div>`;
                        
                        if (result.drug_generation?.best_candidate) {
                            const best = result.drug_generation.best_candidate;
                            html += `<div class="drug-card">
                                <h4>最佳候选药物</h4>
                                <p style="font-family:monospace;font-size:12px;">${best.smiles}</p>
                                <p>亲和力: ${best.affinity?.toFixed(2)} kcal/mol | QED: ${best.qed?.toFixed(3)}</p>
                            </div>`;
                        }
                        
                        document.getElementById('pipelineResultContent').innerHTML = html;
                        document.getElementById('pipelineResults').classList.remove('hidden');
                    } else if (status.status === 'error') {
                        completed = true;
                        document.getElementById('pipelineResultContent').innerHTML = 
                            '<p style="color:red">流程失败: ' + (status.error || 'Unknown') + '</p>';
                        document.getElementById('pipelineResults').classList.remove('hidden');
                    }
                }
            } catch (e) {
                document.getElementById('pipelineResultContent').innerHTML = '<p style="color:red">流程失败: ' + e.message + '</p>';
                document.getElementById('pipelineResults').classList.remove('hidden');
            }
            
            document.getElementById('pipelineLoading').classList.add('hidden');
        }
        
        // Tab切换
        function switchProteinTab(tab) {
            document.querySelectorAll('#section-protein .tab').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById('protein-alphafold').classList.toggle('hidden', tab !== 'alphafold');
            document.getElementById('protein-local').classList.toggle('hidden', tab !== 'local');
        }
        
        function switchDockingTab(tab) {
            document.querySelectorAll('#section-docking .tab').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById('docking-vina').classList.toggle('hidden', tab !== 'vina');
            document.getElementById('docking-schrodinger').classList.toggle('hidden', tab !== 'schrodinger');
        }
        
        // 初始化
        checkStatus();
        
        // 精准医疗功能
        let selectedMutations = [];
        
        function toggleDesignParams() {
            const panel = document.getElementById('designParamsPanel');
            const icon = document.getElementById('paramsToggleIcon');
            if (panel.style.display === 'none') {
                panel.style.display = 'block';
                icon.textContent = '▲';
            } else {
                panel.style.display = 'none';
                icon.textContent = '▼';
            }
        }
        
        function resetDesignParams() {
            document.getElementById('minQED').value = '0.5';
            document.getElementById('maxToxicity').value = '0.3';
            document.getElementById('minSolubility').value = '-5';
            document.getElementById('minLogP').value = '0';
            document.getElementById('maxLogP').value = '5';
            document.getElementById('minMW').value = '200';
            document.getElementById('maxMW').value = '600';
            document.getElementById('maxBindingEnergy').value = '-7';
            document.getElementById('checkPAINS').checked = true;
            document.getElementById('checkToxicophores').checked = true;
            document.getElementById('checkHERG').checked = true;
            document.getElementById('maxIterations').value = '5';
        }
        
        function getDesignParams() {
            return {
                min_qed: parseFloat(document.getElementById('minQED').value) || 0.5,
                max_toxicity: parseFloat(document.getElementById('maxToxicity').value) || 0.3,
                min_solubility: parseFloat(document.getElementById('minSolubility').value) || -5,
                min_logp: parseFloat(document.getElementById('minLogP').value) || 0,
                max_logp: parseFloat(document.getElementById('maxLogP').value) || 5,
                min_mw: parseFloat(document.getElementById('minMW').value) || 200,
                max_mw: parseFloat(document.getElementById('maxMW').value) || 600,
                max_binding_energy: parseFloat(document.getElementById('maxBindingEnergy').value) || -7,
                check_pains: document.getElementById('checkPAINS').checked,
                check_toxicophores: document.getElementById('checkToxicophores').checked,
                check_herg: document.getElementById('checkHERG').checked,
                max_iterations: parseInt(document.getElementById('maxIterations').value) || 5
            };
        }
        
        async function loadMutations() {
            const gene = document.getElementById('precisionGene').value;
            try {
                const res = await axios.get(`/precision_medicine/mutations/${gene}`);
                const mutations = res.data.mutations || [];
                
                let html = '<div style="display:flex;flex-wrap:wrap;gap:10px;">';
                mutations.forEach(m => {
                    html += `<div class="mutation-chip" onclick="toggleMutation(this, '${m.name}', ${m.position}, '${m.wild_type}', '${m.mutant}')"
                        style="padding:8px 12px;background:rgba(0,212,255,0.2);border-radius:20px;cursor:pointer;font-size:13px;"
                        data-name="${m.name}" data-pos="${m.position}" data-wt="${m.wild_type}" data-mt="${m.mutant}">
                        ${m.name} - ${m.description}
                    </div>`;
                });
                html += '</div>';
                
                document.getElementById('mutationList').innerHTML = html;
            } catch (e) {
                document.getElementById('mutationList').innerHTML = '<p style="color:red">加载失败: ' + e.message + '</p>';
            }
        }
        
        function toggleMutation(el, name, pos, wt, mt) {
            const idx = selectedMutations.findIndex(m => m.name === name);
            if (idx >= 0) {
                selectedMutations.splice(idx, 1);
                el.style.background = 'rgba(0,212,255,0.2)';
            } else {
                selectedMutations.push({name, position: pos, wild_type: wt, mutant: mt});
                el.style.background = 'rgba(0,212,255,0.6)';
            }
            updateSelectedMutations();
        }
        
        function addCustomMutation() {
            const pos = parseInt(document.getElementById('customMutationPos').value);
            const wt = document.getElementById('customMutationWT').value.toUpperCase();
            const mt = document.getElementById('customMutationMT').value.toUpperCase();
            
            if (!pos || !wt || !mt) {
                alert('请填写完整的突变信息');
                return;
            }
            
            const name = `${wt}${pos}${mt}`;
            if (!selectedMutations.find(m => m.name === name)) {
                selectedMutations.push({name, position: pos, wild_type: wt, mutant: mt});
                updateSelectedMutations();
            }
            
            document.getElementById('customMutationPos').value = '';
            document.getElementById('customMutationWT').value = '';
            document.getElementById('customMutationMT').value = '';
        }
        
        function updateSelectedMutations() {
            if (selectedMutations.length === 0) {
                document.getElementById('selectedMutations').innerHTML = '<span style="color:#888">未选择突变</span>';
                return;
            }
            
            let html = '<div style="display:flex;flex-wrap:wrap;gap:8px;">';
            selectedMutations.forEach((m, i) => {
                html += `<div style="padding:6px 12px;background:#4ade80;color:#000;border-radius:16px;font-size:12px;">
                    ${m.name}
                    <span onclick="removeMutation(${i})" style="margin-left:8px;cursor:pointer;">×</span>
                </div>`;
            });
            html += '</div>';
            document.getElementById('selectedMutations').innerHTML = html;
        }
        
        function removeMutation(idx) {
            selectedMutations.splice(idx, 1);
            updateSelectedMutations();
        }
        
        async function runPrecisionAnalysis() {
            const gene = document.getElementById('precisionGene').value;
            
            document.getElementById('precisionLoading').classList.remove('hidden');
            document.getElementById('precisionResults').classList.add('hidden');
            document.getElementById('precisionProgress').textContent = '启动分析...';
            
            try {
                const payload = { 
                    gene_name: gene,
                    design_params: getDesignParams()
                };
                if (selectedMutations.length > 0) {
                    payload.mutations = selectedMutations;
                }
                
                const res = await axios.post('/precision_medicine/analyze', payload);
                const jobId = res.data.job_id;
                
                document.getElementById('precisionProgress').textContent = '任务已启动: ' + jobId;
                
                let completed = false;
                while (!completed) {
                    await new Promise(r => setTimeout(r, 2000));
                    const statusRes = await axios.get(`/precision_medicine/status/${jobId}`);
                    const status = statusRes.data;
                    
                    document.getElementById('precisionProgress').textContent = 
                        `阶段: ${status.stage || '处理中'} - 进度: ${status.progress || 0}%`;
                    
                    if (status.status === 'completed') {
                        completed = true;
                        const resultRes = await axios.get(`/precision_medicine/result/${jobId}`);
                        const result = resultRes.data;
                        
                        let html = `<div class="gene-card">
                            <h4>🎯 精准医疗分析完成</h4>
                            <div class="gene-info">
                                <div class="gene-info-item"><span>基因:</span> ${result.gene || gene}</div>
                                <div class="gene-info-item"><span>耗时:</span> ${result.elapsed?.toFixed(2) || 'N/A'}秒</div>
                            </div>
                        </div>`;
                        
                        if (result.wild_type_structure) {
                            html += `<div class="gene-card">
                                <h4>野生型结构</h4>
                                <p>来源: ${result.wild_type_structure.source || 'AlphaFold DB'}</p>
                                <p>置信度: ${result.wild_type_structure.confidence?.mean_plddt?.toFixed(1) || 'N/A'}</p>
                            </div>`;
                        }
                        
                        if (result.detected_mutations && result.detected_mutations.length > 0) {
                            html += '<div class="gene-card"><h4>检测到的突变</h4><ul>';
                            result.detected_mutations.forEach(m => {
                                html += `<li>${m.name || m} - 位置: ${m.position || 'N/A'}</li>`;
                            });
                            html += '</ul></div>';
                        }
                        
                        if (result.mutation_analyses && result.mutation_analyses.length > 0) {
                            html += '<h4 style="margin:20px 0 10px;">突变影响分析</h4>';
                            result.mutation_analyses.forEach(analysis => {
                                const impact = analysis.impact || {};
                                const stabilityColors = {
                                    'decreased': '#ef4444',
                                    'likely_decreased': '#f59e0b',
                                    'moderate': '#f59e0b',
                                    'minimal': '#4ade80',
                                    'increased': '#4ade80',
                                    'insufficient_data': '#888'
                                };
                                const bindingColors = {
                                    'altered': '#ef4444',
                                    'likely_altered': '#f59e0b',
                                    'potentially_altered': '#f59e0b',
                                    'outside_known_regions': '#4ade80',
                                    'insufficient_data': '#888'
                                };
                                const riskColors = {
                                    'high': '#ef4444',
                                    'moderate': '#f59e0b',
                                    'low': '#4ade80'
                                };
                                const stabilityLabels = {
                                    'decreased': '降低',
                                    'likely_decreased': '可能降低',
                                    'moderate': '中度变化',
                                    'minimal': '影响较小',
                                    'increased': '增加',
                                    'insufficient_data': '数据不足'
                                };
                                const bindingLabels = {
                                    'altered': '已改变',
                                    'likely_altered': '可能改变',
                                    'potentially_altered': '潜在影响',
                                    'outside_known_regions': '非关键区域',
                                    'insufficient_data': '数据不足'
                                };
                                const riskLabels = {
                                    'high': '高风险',
                                    'moderate': '中等风险',
                                    'low': '低风险'
                                };
                                
                                html += `<div class="drug-card" style="margin-bottom:15px;">
                                    <h4 style="display:flex;justify-content:space-between;align-items:center;">
                                        <span>${analysis.mutation?.name || '突变'}</span>
                                        <span style="font-size:12px;padding:4px 12px;border-radius:12px;background:${riskColors[impact.drug_resistance_risk] || '#888'}33;color:${riskColors[impact.drug_resistance_risk] || '#888'};">
                                            ${riskLabels[impact.drug_resistance_risk] || '未知'}
                                        </span>
                                    </h4>
                                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:10px 0;">
                                        <div>
                                            <span style="color:#888;font-size:12px;">结构稳定性</span>
                                            <p style="color:${stabilityColors[impact.stability_change] || '#888'};margin:4px 0;">
                                                ${stabilityLabels[impact.stability_change] || impact.stability_change || '未知'}
                                            </p>
                                        </div>
                                        <div>
                                            <span style="color:#888;font-size:12px;">结合位点影响</span>
                                            <p style="color:${bindingColors[impact.binding_site_impact] || '#888'};margin:4px 0;">
                                                ${bindingLabels[impact.binding_site_impact] || impact.binding_site_impact || '未知'}
                                            </p>
                                        </div>
                                    </div>`;
                                
                                if (impact.structural_changes && impact.structural_changes.length > 0) {
                                    html += '<div style="background:rgba(0,0,0,0.2);padding:10px;border-radius:6px;margin-top:10px;">';
                                    html += '<p style="color:#888;font-size:12px;margin-bottom:5px;">结构变化详情:</p>';
                                    html += '<ul style="margin:0;padding-left:20px;font-size:13px;">';
                                    impact.structural_changes.forEach(change => {
                                        html += `<li>${change}</li>`;
                                    });
                                    html += '</ul></div>';
                                }
                                
                                if (analysis.recommended_drugs && analysis.recommended_drugs.length > 0) {
                                    html += `<p style="margin-top:10px;"><strong>推荐药物:</strong> ${analysis.recommended_drugs.map(d => d.name).join(', ')}</p>`;
                                }
                                
                                html += '</div>';
                            });
                        }
                        
                        if (result.recommended_drugs && result.recommended_drugs.length > 0) {
                            html += `<div class="gene-card" style="border:2px solid #4ade80;">
                                <h4 style="color:#4ade80;">💊 推荐药物 (FDA批准)</h4>
                                <p style="font-size:12px;color:#888;margin-bottom:10px;">${result.drug_recommendation_mode || '已知突变'}</p>
                                <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:10px;">`;
                            result.recommended_drugs.forEach(drug => {
                                html += `<span style="padding:8px 16px;background:#4ade80;color:#000;border-radius:20px;">${drug}</span>`;
                            });
                            html += '</div></div>';
                        }
                        
                        if (result.generated_drugs && result.generated_drugs.length > 0) {
                            html += `<div class="gene-card" style="border:2px solid #00d4ff;">
                                <h4 style="color:#00d4ff;">🧪 生成的新分子候选</h4>
                                <p style="font-size:12px;color:#888;margin-bottom:10px;">${result.drug_recommendation_mode || '基于种子药物改造'}</p>
                                ${result.schrodinger_used ? '<p style="font-size:11px;color:#4ade80;">✓ 已使用薛定谔Glide进行对接验证</p>' : ''}`;
                            result.generated_drugs.forEach((drug, i) => {
                                const dockingInfo = drug.docking || {};
                                const dockingScore = dockingInfo.docking_score;
                                const dockingPassed = dockingInfo.passed_docking !== false;
                                
                                html += `<div class="drug-card" style="margin-top:10px;">
                                    <h4 style="display:flex;justify-content:space-between;">
                                        <span>候选 #${i+1}</span>
                                        ${drug.passed_filters ? '<span style="color:#4ade80;font-size:11px;">✓ 通过筛选</span>' : '<span style="color:#f59e0b;font-size:11px;">⚠ 部分未达标</span>'}
                                    </h4>
                                    <p style="font-family:monospace;font-size:11px;word-break:break-all;background:rgba(0,0,0,0.3);padding:8px;border-radius:4px;">${drug.smiles}</p>
                                    <div class="drug-scores">
                                        <div class="score-item"><div class="score-value">${drug.mw || 'N/A'}</div><div class="score-label">MW</div></div>
                                        <div class="score-item"><div class="score-value">${drug.logp || 'N/A'}</div><div class="score-label">LogP</div></div>
                                        <div class="score-item"><div class="score-value">${drug.qed || 'N/A'}</div><div class="score-label">QED</div></div>
                                        ${dockingScore !== null ? `<div class="score-item"><div class="score-value" style="color:${dockingPassed ? '#4ade80' : '#f59e0b'}">${dockingScore.toFixed(1)}</div><div class="score-label">对接分</div></div>` : ''}
                                    </div>
                                    <p style="font-size:11px;color:#888;">来源: ${drug.source || 'unknown'}</p>
                                    ${dockingInfo.docking_performed ? `<p style="font-size:11px;color:${dockingPassed ? '#4ade80' : '#f59e0b'};">对接评分: ${dockingScore?.toFixed(2) || 'N/A'} kcal/mol ${dockingPassed ? '✓' : '⚠ 未达标'}</p>` : ''}
                                    ${drug.filter_details && drug.filter_details.length > 0 ? `<p style="font-size:10px;color:#f59e0b;">筛选详情: ${drug.filter_details.join(', ')}</p>` : ''}
                                </div>`;
                            });
                            html += '</div>';
                        }
                        
                        if (!result.recommended_drugs?.length && !result.generated_drugs?.length) {
                            html += `<div class="gene-card" style="border:2px solid #f59e0b;">
                                <h4 style="color:#f59e0b;">⚠️ 未找到推荐药物</h4>
                                <p>该突变暂无已知有效药物，建议咨询临床专家。</p>
                            </div>`;
                        }
                        
                        document.getElementById('precisionResultContent').innerHTML = html;
                        document.getElementById('precisionResults').classList.remove('hidden');
                    } else if (status.status === 'error') {
                        completed = true;
                        document.getElementById('precisionResultContent').innerHTML = 
                            '<p style="color:red">分析失败: ' + (status.error || 'Unknown') + '</p>';
                        document.getElementById('precisionResults').classList.remove('hidden');
                    }
                }
            } catch (e) {
                document.getElementById('precisionResultContent').innerHTML = '<p style="color:red">分析失败: ' + e.message + '</p>';
                document.getElementById('precisionResults').classList.remove('hidden');
            }
            
            document.getElementById('precisionLoading').classList.add('hidden');
        }
        
        updateSelectedMutations();
    </script>
</body>
</html>
"""

def get_html_response():
    """返回HTML响应"""
    return HTMLResponse(content=HTML_CONTENT)

if __name__ == "__main__":
    print("Frontend module loaded")
