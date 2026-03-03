import React, { useState, useRef } from 'react';
import {
  Box,
  Container,
  TextField,
  Button,
  Card,
  CardContent,
  Typography,
  Grid,
  Paper,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Slider,
  Alert,
  CircularProgress,
  InputAdornment,
  IconButton
} from '@mui/material';
import SendIcon from '@mui/icons-material/Send';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import DescriptionIcon from '@mui/icons-material/Description';

interface GeneDrugResult {
  job_id: string;
  status: string;
  message: string;
  results?: any;
}

const COMMON_DRUGS = [
  { name: '奥希替尼 (Osimertinib)', smiles: 'CCOC1=CC=C(C=C1)C(=O)N(C)CCC2=CNC3=C2C=CC(=O)N3', target: 'EGFR' },
  { name: '吉非替尼 (Gefitinib)', smiles: 'COC1=C(C=C2C(=C1)N=CC(=N2)C3=CC(=C(C=C3)F)N(CC)CCO)', target: 'EGFR' },
  { name: '阿来替尼 (Alectinib)', smiles: 'CC1=CC2=C(C=C1)N=C(N2)C3=CC(=C(C=C3)CN4CCN(CC4)C)O', target: 'ALK' },
  { name: '维莫罗非尼 (Vemurafenib)', smiles: 'C1=C(C(=O)N2C(=C1)C(=NC=N2)C3=CC(=C(C=CC3)Cl)C4=CC=C(C=C4)S(=O)(=O)N', target: 'BRAF' },
  { name: '克唑替尼 (Crizotinib)', smiles: 'C1=CC2=C(N=C(N2C1)C3=CC=C(C=C3)N(C4=CC=CC=C4Cl)C(=O)N)', target: 'ALK/ROS1' },
];

const COMMON_GENES = [
  'EGFR', 'KRAS', 'ALK', 'BRAF', 'ERBB2', 'ROS1', 'MET', 'RET', 'TP53', 'BRCA1'
];

export default function GeneDrugPage() {
  const [drugInput, setDrugInput] = useState('');
  const [geneInput, setGeneInput] = useState('');
  const [inputMode, setInputMode] = useState<'select' | 'file'>('select');
  const [selectedDrug, setSelectedDrug] = useState('');
  const [selectedGene, setSelectedGene] = useState('');
  const [customGene, setCustomGene] = useState('');
  const [geneFile, setGeneFile] = useState<File | null>(null);
  const [geneFileContent, setGeneFileContent] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<GeneDrugResult | null>(null);
  const [error, setError] = useState('');

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      setGeneFile(file);
      const content = await file.text();
      setGeneFileContent(content);
      setInputMode('file');
    }
  };

  const handleSubmit = async () => {
    let drugSmiles = inputMode === 'select' ? COMMON_DRUGS.find(d => d.name === selectedDrug)?.smiles : drugInput;
    let gene = '';
    let geneSequence = '';

    if (inputMode === 'select') {
      gene = selectedGene;
      geneSequence = '';
    } else if (inputMode === 'file') {
      gene = 'FULL_GENOME';  // 标记为全基因组分析
      geneSequence = geneFileContent;
    } else {
      gene = customGene;
    }

    if (!drugSmiles) {
      setError('请输入或选择药物');
      return;
    }
    if (!gene && !geneSequence) {
      setError('请输入或选择基因，或上传基因文件');
      return;
    }

    setIsLoading(true);
    setError('');
    setResult(null);

    try {
      const response = await fetch('http://localhost:8004/gene2drug/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          gene_name: gene,
          gene_sequence: geneSequence,  // 发送完整基因序列
          seed_drug_smiles: drugSmiles,
          max_iterations: 10,
          input_mode: inputMode
        })
      });

      const data = await response.json();
      setResult(data);
    } catch (err) {
      setError('请求失败: ' + String(err));
    } finally {
      setIsLoading(false);
    }
  };

  const getStageStatus = (status: string) => {
    switch (status) {
      case 'completed': return { color: '#4caf50', text: '✓ 完成' };
      case 'running': return { color: '#2196f3', text: '⟳ 进行中' };
      case 'error': return { color: '#f44336', text: '✗ 错误' };
      default: return { color: '#9e9e9e', text: '○ 等待' };
    }
  };

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: '#0a0e17', color: '#fff' }}>
      <Box sx={{ 
        background: 'linear-gradient(135deg, #1a237e 0%, #311b92 50%, #4a148c 100%)',
        py: 8,
        position: 'relative',
        overflow: 'hidden'
      }}>
        <Container maxWidth="lg">
          <Typography variant="h2" sx={{ fontWeight: 700, mb: 2, textAlign: 'center' }}>
            🧬 基因驱动药物定制平台
          </Typography>
          <Typography variant="h5" sx={{ textAlign: 'center', opacity: 0.9, mb: 4 }}>
            输入现有药物 + 患者基因 → 输出个性化定制药物
          </Typography>
          
          <Grid container spacing={3} justifyContent="center">
            <Grid item xs={12} md={5}>
              <Paper sx={{ p: 3, bgcolor: 'rgba(255,255,255,0.1)', backdropFilter: 'blur(10px)' }}>
                <Typography variant="h6" sx={{ mb: 2, color: '#64b5f6' }}>
                  Step 1: 选择药物
                </Typography>
                <FormControl fullWidth sx={{ mb: 2 }}>
                  <InputLabel sx={{ color: '#fff' }}>选择药物</InputLabel>
                  <Select 
                    value={selectedDrug} 
                    onChange={(e) => setSelectedDrug(e.target.value)}
                    label="选择药物"
                    sx={{ color: '#fff' }}
                  >
                    {COMMON_DRUGS.map(drug => (
                      <MenuItem key={drug.name} value={drug.name}>
                        {drug.name} (靶点: {drug.target})
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
                <TextField
                  fullWidth
                  multiline
                  rows={2}
                  label="或输入SMILES"
                  placeholder="输入药物的SMILES结构"
                  value={drugInput}
                  onChange={(e) => setDrugInput(e.target.value)}
                  sx={{ 
                    '& .MuiOutlinedInput-root': { color: '#fff' },
                    '& .MuiInputLabel-root': { color: '#fff' }
                  }}
                />
              </Paper>
            </Grid>

            <Grid item xs={12} md={5}>
              <Paper sx={{ p: 3, bgcolor: 'rgba(255,255,255,0.1)', backdropFilter: 'blur(10px)' }}>
                <Typography variant="h6" sx={{ mb: 2, color: '#81c784' }}>
                  Step 2: 患者基因输入
                </Typography>
                
                <FormControl fullWidth sx={{ mb: 2 }}>
                  <InputLabel sx={{ color: '#fff' }}>输入方式</InputLabel>
                  <Select 
                    value={inputMode} 
                    onChange={(e) => setInputMode(e.target.value as 'select' | 'file')}
                    label="输入方式"
                    sx={{ color: '#fff' }}
                  >
                    <MenuItem value="select">选择已知基因</MenuItem>
                    <MenuItem value="file">上传基因序列文件(FASTA/VCF)</MenuItem>
                  </Select>
                </FormControl>

                {inputMode === 'select' && (
                  <FormControl fullWidth sx={{ mb: 2 }}>
                    <InputLabel sx={{ color: '#fff' }}>选择基因</InputLabel>
                    <Select 
                      value={selectedGene} 
                      onChange={(e) => setSelectedGene(e.target.value)}
                      label="选择基因"
                      sx={{ color: '#fff' }}
                    >
                      {COMMON_GENES.map(gene => (
                        <MenuItem key={gene} value={gene}>{gene}</MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                )}

                {inputMode === 'file' && (
                  <Box sx={{ mb: 2 }}>
                    <Button
                      component="label"
                      variant="outlined"
                      startIcon={<CloudUploadIcon />}
                      fullWidth
                      sx={{ 
                        color: '#fff', 
                        borderColor: '#81c784',
                        py: 1.5
                      }}
                    >
                      选择基因序列文件
                      <input
                        type="file"
                        accept=".fasta,.fa,.vcf,.txt"
                        hidden
                        onChange={handleFileUpload}
                      />
                    </Button>
                    {geneFile && (
                      <Typography variant="body2" sx={{ mt: 1, color: '#81c784' }}>
                        ✓ 已选择: {geneFile.name} ({(geneFile.size / 1024).toFixed(1)} KB)
                      </Typography>
                    )}
                    <Typography variant="caption" sx={{ display: 'block', mt: 1, color: '#aaa' }}>
                      支持 FASTA、VCF、TXT 格式
                    </Typography>
                  </Box>
                )}
              </Paper>
            </Grid>

            <Grid item xs={12} md={2} sx={{ display: 'flex', alignItems: 'center' }}>
              <Button
                fullWidth
                variant="contained"
                size="large"
                onClick={handleSubmit}
                disabled={isLoading}
                startIcon={isLoading ? <CircularProgress size={20} color="inherit" /> : null}
                sx={{
                  py: 3,
                  fontSize: '1.1rem',
                  background: 'linear-gradient(45deg, #7c4dff, #e040fb)',
                  '&:hover': {
                    background: 'linear-gradient(45deg, #651fff, #d500f9)',
                  }
                }}
              >
                {isLoading ? '分析中...' : '开始定制'}
              </Button>
            </Grid>
          </Grid>
        </Container>
      </Box>

      {error && (
        <Container maxWidth="lg" sx={{ mt: 3 }}>
          <Alert severity="error">{error}</Alert>
        </Container>
      )}

      {result && (
        <Container maxWidth="lg" sx={{ mt: 4, mb: 4 }}>
          <Typography variant="h4" sx={{ mb: 3 }}>
            📊 分析结果
          </Typography>

          <Grid container spacing={3}>
            <Grid item xs={12} md={4}>
              <Card sx={{ bgcolor: '#1e1e2e' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ color: '#64b5f6', mb: 2 }}>
                    阶段1: 基因分析
                  </Typography>
                  <Typography variant="body1">
                    {getStageStatus(result.results?.stages?.stage1_alphagenome || '').text}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={4}>
              <Card sx={{ bgcolor: '#1e1e2e' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ color: '#81c784', mb: 2 }}>
                    阶段2: 蛋白结构
                  </Typography>
                  <Typography variant="body1">
                    {getStageStatus(result.results?.stages?.stage2_alphafold || '').text}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={4}>
              <Card sx={{ bgcolor: '#1e1e2e' }}>
                <CardContent>
                  <Typography variant="h6" sx={{ color: '#e040fb', mb: 2 }}>
                    阶段3: 药物优化
                  </Typography>
                  <Typography variant="body1">
                    {getStageStatus(result.results?.stages?.stage3_drug_optimization || '').text}
                  </Typography>
                </CardContent>
              </Card>
            </Grid>
          </Grid>

          {result.results?.drug_optimization?.best_drug && (
            <Card sx={{ mt: 3, bgcolor: '#1e1e2e', border: '2px solid #7c4dff' }}>
              <CardContent>
                <Typography variant="h4" sx={{ color: '#7c4dff', mb: 3 }}>
                  ✨ 定制化药物结果
                </Typography>
                <Paper sx={{ p: 2, bgcolor: '#121212', mb: 2, wordBreak: 'break-all' }}>
                  {result.results.drug_optimization.best_drug.smiles}
                </Paper>
                <Grid container spacing={2}>
                  <Grid item xs={4}>
                    <Paper sx={{ p: 2, bgcolor: '#121212', textAlign: 'center' }}>
                      <Typography variant="h5" sx={{ color: '#4caf50' }}>
                        {result.results.drug_optimization.best_drug.predicted_affinity?.toFixed(2)}
                      </Typography>
                      <Typography variant="caption">结合能</Typography>
                    </Paper>
                  </Grid>
                  <Grid item xs={4}>
                    <Paper sx={{ p: 2, bgcolor: '#121212', textAlign: 'center' }}>
                      <Typography variant="h5" sx={{ color: '#64b5f6' }}>
                        {result.results.drug_optimization.best_drug.qed_score?.toFixed(2)}
                      </Typography>
                      <Typography variant="caption">类药性</Typography>
                    </Paper>
                  </Grid>
                  <Grid item xs={4}>
                    <Paper sx={{ p: 2, bgcolor: '#121212', textAlign: 'center' }}>
                      <Typography variant="h5" sx={{ color: '#4caf50' }}>
                        {result.results.drug_optimization.best_drug.toxicity?.toFixed(2)}
                      </Typography>
                      <Typography variant="caption">毒性</Typography>
                    </Paper>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          )}
        </Container>
      )}

      <Box sx={{ bgcolor: '#0d1117', py: 8 }}>
        <Container maxWidth="lg">
          <Typography variant="h4" sx={{ textAlign: 'center', mb: 4 }}>
            🔬 工作流程
          </Typography>
          <Grid container spacing={3}>
            <Grid item xs={12} md={3}>
              <Box sx={{ textAlign: 'center' }}>
                <Box sx={{ width: 80, height: 80, borderRadius: '50%', bgcolor: '#1a237e', display: 'flex', alignItems: 'center', justifyContent: 'center', mx: 'auto', mb: 2 }}>
                  <Typography variant="h4">💊</Typography>
                </Box>
                <Typography variant="h6">1. 输入现有药物</Typography>
                <Typography variant="body2" sx={{ color: '#9e9e9e' }}>
                  选择市场已有的药物
                </Typography>
              </Box>
            </Grid>
            <Grid item xs={12} md={3}>
              <Box sx={{ textAlign: 'center' }}>
                <Box sx={{ width: 80, height: 80, borderRadius: '50%', bgcolor: '#1b5e20', display: 'flex', alignItems: 'center', justifyContent: 'center', mx: 'auto', mb: 2 }}>
                  <Typography variant="h4">🧬</Typography>
                </Box>
                <Typography variant="h6">2. 输入患者基因</Typography>
                <Typography variant="body2" sx={{ color: '#9e9e9e' }}>
                  输入患者基因序列
                </Typography>
              </Box>
            </Grid>
            <Grid item xs={12} md={3}>
              <Box sx={{ textAlign: 'center' }}>
                <Box sx={{ width: 80, height: 80, borderRadius: '50%', bgcolor: '#4a148c', display: 'flex', alignItems: 'center', justifyContent: 'center', mx: 'auto', mb: 2 }}>
                  <Typography variant="h4">🔬</Typography>
                </Box>
                <Typography variant="h6">3. AI分析优化</Typography>
                <Typography variant="body2" sx={{ color: '#9e9e9e' }}>
                  AlphaGenome + AlphaFold
                </Typography>
              </Box>
            </Grid>
            <Grid item xs={12} md={3}>
              <Box sx={{ textAlign: 'center' }}>
                <Box sx={{ width: 80, height: 80, borderRadius: '50%', bgcolor: '#880e4f', display: 'flex', alignItems: 'center', justifyContent: 'center', mx: 'auto', mb: 2 }}>
                  <Typography variant="h4">✨</Typography>
                </Box>
                <Typography variant="h6">4. 输出定制药物</Typography>
                <Typography variant="body2" sx={{ color: '#9e9e9e' }}>
                  针对该患者的优化药物
                </Typography>
              </Box>
            </Grid>
          </Grid>
        </Container>
      </Box>
    </Box>
  );
}
