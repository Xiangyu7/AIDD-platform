import { useState, useEffect } from 'react'
import { Card, Button, Space, Modal, Row, Col, Progress, Drawer, Tag, Table, Tabs, Input, Select } from 'antd'
import { EyeOutlined, ReloadOutlined, DownloadOutlined, FilePdfOutlined, CheckCircleOutlined, WarningOutlined, CloseCircleOutlined, SearchOutlined } from '@ant-design/icons'
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, BarChart, Bar, PieChart, Pie, Legend } from 'recharts'
import { getJobs, getJobStatus, deleteJob, deleteAllJobs } from '../api/pipeline'

const COLORS = ['#667eea', '#764ba2', '#f093fb', '#f5576c', '#11998e', '#38ef7d']

interface Molecule {
  smiles: string
  affinity: number
  qed: number
  toxicity: number
  [key: string]: any
}

function ResultsPage() {
  const [jobs, setJobs] = useState<any[]>([])
  const [selectedJob, setSelectedJob] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [molecules, setMolecules] = useState<Molecule[]>([])
  const [allMolecules, setAllMolecules] = useState<Molecule[]>([])
  const [drawerVisible, setDrawerVisible] = useState(false)
  const [selectedMolecule, setSelectedMolecule] = useState<Molecule | null>(null)
  const [reportModalVisible, setReportModalVisible] = useState(false)
  const [searchJobId, setSearchJobId] = useState('')
  const [moleculeFilter, setMoleculeFilter] = useState<string>('all')

  useEffect(() => {
    loadJobs()
  }, [])

  useEffect(() => {
    if (selectedJob?.results) {
      const allMols = selectedJob.results.all_molecules || selectedJob.results.top_candidates || []
      setAllMolecules(allMols)
      setMolecules(allMols)
    }
  }, [selectedJob])

  useEffect(() => {
    if (moleculeFilter === 'all') {
      setMolecules(allMolecules)
    } else if (moleculeFilter === 'high_quality') {
      setMolecules(allMolecules.filter(m => m.affinity < -7 && m.qed > 0.5 && m.toxicity < 0.3))
    } else if (moleculeFilter === 'low_quality') {
      setMolecules(allMolecules.filter(m => m.affinity >= -7 || m.qed <= 0.5 || m.toxicity >= 0.3))
    }
  }, [moleculeFilter, allMolecules])

  const loadJobs = async () => {
    setLoading(true)
    try {
      const data = await getJobs()
      const completedJobs = (data.jobs || []).filter((j: any) => j.status === 'completed')
      setJobs(completedJobs)
      if (completedJobs.length > 0 && !selectedJob) {
        setSelectedJob(completedJobs[0])
      }
    } catch (error) {
      console.error('Failed to load jobs:', error)
    } finally {
      setLoading(false)
    }
  }

  const loadJobDetails = async (jobId: string) => {
    try {
      const data = await getJobStatus(jobId)
      setSelectedJob(data)
    } catch (error) {
      console.error('Failed to load job details:', error)
    }
  }

  const handleSearchByJobId = () => {
    if (searchJobId.trim()) {
      loadJobDetails(searchJobId.trim())
    }
  }

  const generateReport = () => {
    if (!selectedJob) return
    
    const topMolecules = molecules.slice(0, 10)
    const avgAffinity = molecules.reduce((sum, m) => sum + m.affinity, 0) / molecules.length
    const avgQED = molecules.reduce((sum, m) => sum + m.qed, 0) / molecules.length
    const avgToxicity = molecules.reduce((sum, m) => sum + m.toxicity, 0) / molecules.length
    const highQualityCount = molecules.filter(m => m.affinity < -7 && m.qed > 0.5 && m.toxicity < 0.3).length

    const reportHtml = `
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>AIDD 分子生成报告 - ${selectedJob.job_id}</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { 
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; 
      background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
      min-height: 100vh; padding: 40px;
    }
    .report-container { 
      max-width: 900px; margin: 0 auto; 
      background: white; border-radius: 24px; 
      box-shadow: 0 20px 60px rgba(0,0,0,0.3); overflow: hidden;
    }
    .report-header { 
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white; padding: 40px; text-align: center;
    }
    .report-header h1 { font-size: 32px; margin-bottom: 8px; }
    .report-header p { opacity: 0.9; font-size: 14px; }
    .report-body { padding: 40px; }
    .metrics-grid { 
      display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 40px;
    }
    .metric-box { 
      background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
      border-radius: 16px; padding: 24px; text-align: center;
    }
    .metric-value { 
      font-size: 28px; font-weight: 700; 
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .metric-label { font-size: 14px; color: #718096; margin-top: 8px; }
    .section { margin-bottom: 32px; }
    .section-title { 
      font-size: 20px; font-weight: 600; color: #1a202c; 
      margin-bottom: 16px; padding-bottom: 12px; border-bottom: 2px solid #e4e8ec;
    }
    .molecule-card { 
      background: #f7fafc; border-radius: 12px; padding: 16px; margin-bottom: 12px;
    }
    .molecule-header { 
      display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;
    }
    .molecule-smiles { 
      font-family: monospace; font-size: 12px; color: #2d3748; 
      background: white; padding: 8px 12px; border-radius: 8px;
    }
    .property-tag { 
      display: inline-block; padding: 4px 12px; border-radius: 20px; 
      font-size: 12px; font-weight: 500; margin-right: 8px;
    }
    .tag-affinity { background: #d4edda; color: #0d5c2f; }
    .tag-qed { background: #cce5ff; color: #004085; }
    .tag-toxicity { background: #f8d7da; color: #721c24; }
    .summary-box { 
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      color: white; border-radius: 16px; padding: 24px; margin-top: 32px;
    }
    .summary-title { font-size: 18px; font-weight: 600; margin-bottom: 12px; }
    .summary-text { font-size: 14px; line-height: 1.6; opacity: 0.95; }
    .footer { 
      background: #f7fafc; padding: 24px; text-align: center; 
      color: #718096; font-size: 12px;
    }
  </style>
</head>
<body>
  <div class="report-container">
    <div class="report-header">
      <h1>🧪 AIDD 分子生成报告</h1>
      <p>任务ID: ${selectedJob.job_id} | 生成时间: ${new Date(selectedJob.updated_at).toLocaleString()}</p>
    </div>
    <div class="report-body">
      <div class="metrics-grid">
        <div class="metric-box">
          <div class="metric-value">${selectedJob.results?.total_generated || 0}</div>
          <div class="metric-label">生成分子数</div>
        </div>
        <div class="metric-box">
          <div class="metric-value">${highQualityCount}</div>
          <div class="metric-label">高质量分子</div>
        </div>
        <div class="metric-box">
          <div class="metric-value">${avgAffinity.toFixed(2)}</div>
          <div class="metric-label">平均亲和力</div>
        </div>
        <div class="metric-box">
          <div class="metric-value">${avgQED.toFixed(2)}</div>
          <div class="metric-label">平均类药性</div>
        </div>
      </div>

      <div class="section">
        <div class="section-title">📊 分子属性分布</div>
        <div class="metrics-grid" style="grid-template-columns: repeat(3, 1fr);">
          <div class="metric-box">
            <div class="metric-value" style="color: ${avgAffinity < -7 ? '#38ef7d' : '#f5576c'}">${avgAffinity.toFixed(2)}</div>
            <div class="metric-label">平均结合亲和力 (kcal/mol)</div>
            <small style="color: ${avgAffinity < -7 ? '#0d5c2f' : '#7b241c'}">
              ${avgAffinity < -7 ? '✓ 优秀' : '○ 良好'}
            </small>
          </div>
          <div class="metric-box">
            <div class="metric-value" style="color: ${avgQED > 0.5 ? '#38ef7d' : '#f5576c'}">${avgQED.toFixed(2)}</div>
            <div class="metric-label">平均类药性评分 (QED)</div>
            <small style="color: ${avgQED > 0.5 ? '#0d5c2f' : '#7b241c'}">
              ${avgQED > 0.5 ? '✓ 良好' : '○ 需优化'}
            </small>
          </div>
          <div class="metric-box">
            <div class="metric-value" style="color: ${avgToxicity < 0.3 ? '#38ef7d' : '#f5576c'}">${avgToxicity.toFixed(2)}</div>
            <div class="metric-label">平均毒性预测</div>
            <small style="color: ${avgToxicity < 0.3 ? '#0d5c2f' : '#7b241c'}">
              ${avgToxicity < 0.3 ? '✓ 低毒' : '○ 需注意'}
            </small>
          </div>
        </div>
      </div>

      <div class="section">
        <div class="section-title">🏆 Top 10 候选分子</div>
        ${topMolecules.map((m, i) => `
          <div class="molecule-card" style="${i === 0 ? 'border: 2px solid #667eea;' : ''}">
            <div class="molecule-header">
              <span style="font-weight: 600; color: #667eea;">#${i + 1}</span>
              <div>
                <span class="property-tag tag-affinity">亲和力: ${m.affinity.toFixed(2)}</span>
                <span class="property-tag tag-qed">QED: ${m.qed.toFixed(2)}</span>
                <span class="property-tag tag-toxicity">毒性: ${m.toxicity.toFixed(2)}</span>
              </div>
            </div>
            <div class="molecule-smiles">${m.smiles}</div>
          </div>
        `).join('')}
      </div>

      <div class="summary-box">
        <div class="summary-title">📋 分析总结</div>
        <div class="summary-text">
          本次分子生成任务共产生 <strong>${selectedJob.results?.total_generated || 0}</strong> 个分子，<br/>
          其中 <strong>${highQualityCount}</strong> 个分子展现出良好的成药潜力（高亲和力 + 高类药性 + 低毒性）。<br/><br/>
          ${avgAffinity < -7 ? '✓ 结合亲和力表现优异，平均值低于-7 kcal/mol。' : '○ 结合亲和力尚可，建议进一步优化。'}<br/>
          ${avgQED > 0.5 ? '✓ 类药性良好，符合Lipinski五规则。' : '○ 类药性有待提高。'}<br/>
          ${avgToxicity < 0.3 ? '✓ 毒性风险较低，适合进一步开发。' : '○ 存在一定毒性风险，需谨慎评估。'}<br/><br/>
          建议优先选择亲和力 <-8、QED > 0.6、毒性 < 0.2 的分子进行后续实验验证。
        </div>
      </div>
    </div>
    <div class="footer">
      由 AIDD (AI-Driven Drug Discovery) 平台生成 | 报告时间: ${new Date().toLocaleString()}
    </div>
  </div>
</body>
</html>
    `
    
    const blob = new Blob([reportHtml], { type: 'text/html' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `AIDD_Report_${selectedJob.job_id}.html`
    a.click()
    URL.revokeObjectURL(url)
  }

  const filteredMolecules = molecules

  const chartData = filteredMolecules.map((m, idx) => ({
    x: m.affinity,
    y: m.qed,
    z: m.toxicity,
    smiles: m.smiles,
    index: idx,
  }))

  const affinityDistribution = [
    { name: '< -10', value: molecules.filter(m => m.affinity < -10).length },
    { name: '-10 ~ -8', value: molecules.filter(m => m.affinity >= -10 && m.affinity < -8).length },
    { name: '-8 ~ -6', value: molecules.filter(m => m.affinity >= -8 && m.affinity < -6).length },
    { name: '> -6', value: molecules.filter(m => m.affinity >= -6).length },
  ]

  const qedDistribution = [
    { name: '高 (>0.7)', value: molecules.filter(m => m.qed > 0.7).length },
    { name: '中 (0.5-0.7)', value: molecules.filter(m => m.qed >= 0.5 && m.qed <= 0.7).length },
    { name: '低 (<0.5)', value: molecules.filter(m => m.qed < 0.5).length },
  ]

  const topMolecules = molecules

  return (
    <div className="fade-in">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div>
          <h1 className="page-title">📊 分析结果</h1>
          <p className="page-subtitle">查看分子生成任务的详细结果和报告</p>
        </div>
        <Space>
          <Button 
            danger
            icon={<CloseCircleOutlined />}
            className="glass-button"
            onClick={async () => {
              if (window.confirm('确定要清空所有任务吗？此操作不可恢复！')) {
                try {
                  await deleteAllJobs()
                  setJobs([])
                  setSelectedJob(null)
                } catch (error) {
                  console.error('Failed to delete jobs:', error)
                }
              }
            }}
          >
            清空全部
          </Button>
          <Button 
            type="primary" 
            icon={<FilePdfOutlined />} 
            className="glass-button"
            onClick={() => setReportModalVisible(true)}
          >
            生成报告
          </Button>
        </Space>
      </div>

      {jobs.length === 0 ? (
        <div className="section-card" style={{ textAlign: 'center', padding: 60 }}>
          <CheckCircleOutlined style={{ fontSize: 48, color: '#667eea', marginBottom: 16 }} />
          <h3 style={{ color: '#1a202c', marginBottom: 8 }}>暂无已完成的任务</h3>
          <p style={{ color: '#718096' }}>请先在配置页面提交分子生成任务</p>
        </div>
      ) : (
        <>
          <Card style={{ marginBottom: 16 }}>
            <Row gutter={16} align="middle">
              <Col>
                <Input.Search
                  placeholder="输入Job ID搜索"
                  value={searchJobId}
                  onChange={(e) => setSearchJobId(e.target.value)}
                  onSearch={handleSearchByJobId}
                  style={{ width: 250 }}
                  enterButton={<><SearchOutlined /> 搜索</>}
                />
              </Col>
              <Col>
                <Select
                  value={moleculeFilter}
                  onChange={setMoleculeFilter}
                  style={{ width: 180 }}
                  options={[
                    { value: 'all', label: '显示全部分子' },
                    { value: 'high_quality', label: '只显示高质量分子' },
                    { value: 'low_quality', label: '只显示低质量分子' },
                  ]}
                />
              </Col>
              <Col>
                <span style={{ color: '#666' }}>
                  当前任务: <strong>{selectedJob?.job_id || '-'}</strong> | 
                  显示: <strong>{molecules.length}</strong> / {allMolecules.length} 个分子
                </span>
              </Col>
              <Col>
                {selectedJob?.results?.sdf_file && (
                  <Button 
                    type="primary"
                    icon={<DownloadOutlined />}
                    onClick={() => {
                      const baseUrl = window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1' 
                        ? `${window.location.protocol}//${window.location.host}` 
                        : 'http://localhost:8004'
                      window.open(`${baseUrl}/pipeline/download/${selectedJob.job_id}`, '_blank')
                    }}
                    className="glass-button"
                  >
                    下载SDF文件
                  </Button>
                )}
              </Col>
            </Row>
          </Card>

          <Row gutter={24} style={{ marginBottom: 24 }}>
            <Col span={6}>
              <div className="metric-card">
                <div className="metric-value">{selectedJob?.results?.total_generated || 0}</div>
                <div className="metric-label">生成分子数</div>
              </div>
            </Col>
            <Col span={6}>
              <div className="metric-card">
                <div className="metric-value">{molecules.filter(m => m.affinity < -7 && m.qed > 0.5).length}</div>
                <div className="metric-label">高质量分子</div>
              </div>
            </Col>
            <Col span={6}>
              <div className="metric-card">
                <div className="metric-value">{(molecules.reduce((sum, m) => sum + m.affinity, 0) / molecules.length || 0).toFixed(2)}</div>
                <div className="metric-label">平均亲和力</div>
              </div>
            </Col>
            <Col span={6}>
              <div className="metric-card">
                <div className="metric-value">{(molecules.reduce((sum, m) => sum + m.qed, 0) / molecules.length || 0).toFixed(2)}</div>
                <div className="metric-label">平均类药性</div>
              </div>
            </Col>
          </Row>

          <Row gutter={24}>
            <Col span={16}>
              <div className="section-card">
                <div className="section-title">
                  <span>🧪 全部候选分子 (共 {molecules.length} 个)</span>
                  <Button 
                    type="link" 
                    icon={<DownloadOutlined />}
                    onClick={generateReport}
                  >
                    导出报告
                  </Button>
                </div>
                <Table
                  dataSource={topMolecules}
                  rowKey={(record) => record.smiles}
                  rowSelection={{
                    type: 'checkbox',
                    onChange: (selectedRowKeys, selectedRows) => {
                      console.log('Selected:', selectedRows)
                    }
                  }}
                  pagination={{ pageSize: 20, showSizeChanger: true, showTotal: (total) => `共 ${total} 个分子` }}
                  size="small"
                  scroll={{ x: 800 }}
                  columns={[
                    {
                      title: '#',
                      dataIndex: 'index',
                      key: 'index',
                      width: 50,
                      render: (_: any, __: any, idx: number) => idx + 1,
                    },
                    {
                      title: 'SMILES',
                      dataIndex: 'smiles',
                      key: 'smiles',
                      width: 250,
                      render: (text: string) => (
                        <span style={{ fontFamily: 'monospace', fontSize: '11px', wordBreak: 'break-all' }}>{text}</span>
                      ),
                    },
                    {
                      title: '亲和力',
                      dataIndex: 'affinity',
                      key: 'affinity',
                      render: (val: number) => (
                        <Tag color={val < -7 ? 'green' : val < -5 ? 'orange' : 'red'}>
                          {val.toFixed(2)} kcal/mol
                        </Tag>
                      ),
                    },
                    {
                      title: '类药性',
                      dataIndex: 'qed',
                      key: 'qed',
                      render: (val: number) => (
                        <Progress percent={val * 100} size="small" strokeColor="#667eea" />
                      ),
                    },
                    {
                      title: '毒性',
                      dataIndex: 'toxicity',
                      key: 'toxicity',
                      render: (val: number) => (
                        <Tag color={val < 0.3 ? 'green' : val < 0.7 ? 'orange' : 'red'}>
                          {val.toFixed(2)}
                        </Tag>
                      ),
                    },
                    {
                      title: '',
                      key: 'actions',
                      width: 60,
                      render: (_: any, record: Molecule) => (
                        <Space size="small">
                          <Button
                            type="text"
                            icon={<EyeOutlined />}
                            onClick={() => {
                              setSelectedMolecule(record)
                              setDrawerVisible(true)
                            }}
                          />
                          <Button
                            type="text"
                            icon={<DownloadOutlined />}
                            onClick={() => {
                              const baseUrl = window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1' 
                                ? `${window.location.protocol}//${window.location.host}` 
                                : 'http://localhost:8004'
                              const index = allMolecules.findIndex(m => m.smiles === record.smiles)
                              window.open(`${baseUrl}/pipeline/download/${selectedJob?.job_id}/${index}`, '_blank')
                            }}
                          />
                        </Space>
                      ),
                    },
                  ]}
                />
              </div>
            </Col>
            <Col span={8}>
              <div className="section-card">
                <div className="section-title">📈 亲和力分布</div>
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={affinityDistribution}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" fontSize={12} />
                    <YAxis fontSize={12} />
                    <Tooltip />
                    <Bar dataKey="value" fill="#667eea" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="section-card">
                <div className="section-title">📈 类药性分布</div>
                <ResponsiveContainer width="100%" height={200}>
                  <PieChart>
                    <Pie
                      data={qedDistribution}
                      cx="50%"
                      cy="50%"
                      innerRadius={40}
                      outerRadius={70}
                      paddingAngle={5}
                      dataKey="value"
                    >
                      {qedDistribution.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </Col>
          </Row>

          <div className="section-card" style={{ marginTop: 24 }}>
            <div className="section-title">🎯 亲和力 vs 类药性散点图</div>
            <ResponsiveContainer width="100%" height={400}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" dataKey="x" name="Affinity" unit=" kcal/mol" label={{ value: '结合亲和力 (kcal/mol)', position: 'bottom' }} />
                <YAxis type="number" dataKey="y" name="QED" label={{ value: '类药性 (QED)', angle: -90, position: 'insideLeft' }} />
                <Tooltip
                  cursor={{ strokeDasharray: '3 3' }}
                  content={({ active, payload }) => {
                    if (active && payload && payload.length) {
                      const data = payload[0].payload
                      return (
                        <div style={{ background: 'white', padding: '12px', borderRadius: '8px', boxShadow: '0 4px 12px rgba(0,0,0,0.15)' }}>
                          <p style={{ fontWeight: 600, marginBottom: 8 }}>#{data.index + 1}</p>
                          <p>亲和力: <strong>{data.x.toFixed(2)}</strong> kcal/mol</p>
                          <p>QED: <strong>{data.y.toFixed(2)}</strong></p>
                          <p>毒性: <strong>{data.z.toFixed(2)}</strong></p>
                        </div>
                      )
                    }
                    return null
                  }}
                />
                <Scatter data={chartData} fill="#667eea">
                  {chartData.map((entry, index) => (
                    <Cell 
                      key={`cell-${index}`} 
                      fill={entry.x < -7 && entry.y > 0.5 ? '#38ef7d' : '#667eea'} 
                    />
                  ))}
                </Scatter>
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </>
      )}

      <Drawer
        title="🧪 分子详情"
        placement="right"
        width={450}
        onClose={() => setDrawerVisible(false)}
        open={drawerVisible}
      >
        {selectedMolecule && (
          <div>
            <div style={{ background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', color: 'white', padding: 20, borderRadius: 12, marginBottom: 20 }}>
              <h3 style={{ margin: 0 }}>分子结构</h3>
            </div>
            <div style={{ background: '#f7fafc', padding: 16, borderRadius: 12, marginBottom: 20 }}>
              <code style={{ fontFamily: 'monospace', fontSize: 12, wordBreak: 'break-all' }}>
                {selectedMolecule.smiles}
              </code>
            </div>
            
            <div style={{ marginBottom: 16 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                <span style={{ fontWeight: 600 }}>结合亲和力</span>
                <Tag color={selectedMolecule.affinity < -7 ? 'green' : selectedMolecule.affinity < -5 ? 'orange' : 'red'}>
                  {selectedMolecule.affinity.toFixed(2)} kcal/mol
                </Tag>
              </div>
              <Progress 
                percent={Math.min((selectedMolecule.affinity + 3) / 12 * 100, 100)} 
                strokeColor={selectedMolecule.affinity < -7 ? '#38ef7d' : '#667eea'}
              />
            </div>

            <div style={{ marginBottom: 16 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                <span style={{ fontWeight: 600 }}>类药性 (QED)</span>
                <Tag color={selectedMolecule.qed > 0.7 ? 'green' : selectedMolecule.qed > 0.5 ? 'blue' : 'orange'}>
                  {selectedMolecule.qed.toFixed(2)}
                </Tag>
              </div>
              <Progress 
                percent={selectedMolecule.qed * 100} 
                strokeColor="#667eea"
              />
            </div>

            <div style={{ marginBottom: 16 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                <span style={{ fontWeight: 600 }}>毒性风险</span>
                <Tag color={selectedMolecule.toxicity < 0.3 ? 'green' : selectedMolecule.toxicity < 0.7 ? 'orange' : 'red'}>
                  {selectedMolecule.toxicity.toFixed(2)}
                </Tag>
              </div>
              <Progress 
                percent={selectedMolecule.toxicity * 100} 
                strokeColor={selectedMolecule.toxicity < 0.3 ? '#38ef7d' : '#f5576c'}
              />
            </div>

            <div style={{ marginTop: 24, padding: 16, background: '#f7fafc', borderRadius: 12 }}>
              <h4 style={{ marginBottom: 12 }}>💊 综合评估</h4>
              {selectedMolecule.affinity < -7 && selectedMolecule.qed > 0.5 && selectedMolecule.toxicity < 0.3 ? (
                <div style={{ color: '#0d5c2f', display: 'flex', alignItems: 'center', gap: 8 }}>
                  <CheckCircleOutlined /> 该分子具有良好的成药潜力
                </div>
              ) : (
                <div style={{ color: '#9a7b0a', display: 'flex', alignItems: 'center', gap: 8 }}>
                  <WarningOutlined /> 该分子需要进一步优化
                </div>
              )}
            </div>
          </div>
        )}
      </Drawer>

      <Modal
        title="📄 生成分析报告"
        open={reportModalVisible}
        onCancel={() => setReportModalVisible(false)}
        footer={null}
        width={500}
      >
        <div style={{ textAlign: 'center', padding: '20px 0' }}>
          <FilePdfOutlined style={{ fontSize: 64, color: '#667eea', marginBottom: 20 }} />
          <h3 style={{ marginBottom: 12 }}>导出为 HTML 报告</h3>
          <p style={{ color: '#718096', marginBottom: 24 }}>
            生成一份格式精美的分析报告，可直接在浏览器中打开查看
          </p>
          <Button 
            type="primary" 
            size="large"
            icon={<DownloadOutlined />}
            className="glass-button"
            onClick={() => {
              generateReport()
              setReportModalVisible(false)
            }}
          >
            下载报告
          </Button>
        </div>
      </Modal>
    </div>
  )
}

export default ResultsPage
