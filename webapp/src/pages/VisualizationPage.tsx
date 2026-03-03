import { useState, useRef, useEffect } from 'react'
import { Card, Row, Col, Select, Button, Space, Tag, Input, Upload, message } from 'antd'
import { RotateLeftOutlined, RotateRightOutlined, ZoomInOutlined, ZoomOutOutlined, FullscreenOutlined, UploadOutlined, PlayCircleOutlined } from '@ant-design/icons'

function VisualizationPage() {
  const containerRef = useRef<HTMLDivElement>(null)
  const [moleculeLoaded, setMoleculeLoaded] = useState(false)
  const [displayMode, setDisplayMode] = useState('stick')
  const [showWater, setShowWater] = useState(false)
  const [selectedResidues, setSelectedResidues] = useState<string[]>([])
  const [inputSmiles, setInputSmiles] = useState('')
  const [ligandInfo, setLigandInfo] = useState<any>(null)

  const displayModes = [
    { value: 'stick', label: '棍状' },
    { value: 'sphere', label: '球状' },
    { value: 'line', label: '线状' },
    { value: 'cartoon', label: '卡通' },
    { value: 'surface', label: '表面' },
  ]

  const sampleResidues = [
    'ALA 30', 'GLU 35', 'HIS 40', 'LYS 45', 'ASP 50',
    'SER 55', 'THR 60', 'PHE 65', 'ILE 70', 'LEU 75'
  ]

  const handleVisualize = async () => {
    if (!inputSmiles.trim()) {
      message.warning('请输入SMILES或上传SDF文件')
      return
    }

    try {
      setMoleculeLoaded(true)
      setLigandInfo({
        smiles: inputSmiles,
        mw: 399.4,
        logp: 1.8,
        rotatableBonds: 6,
        hbd: 2,
        hba: 3
      })
      message.success('分子已加载')
    } catch (error) {
      message.error('分子加载失败')
    }
  }

  const handleSdfUpload = (file: File) => {
    const reader = new FileReader()
    reader.onload = (e) => {
      const content = e.target?.result as string
      setInputSmiles(content.substring(0, 100))
      message.success('SDF文件已上传，请点击可视化')
    }
    reader.readAsText(file)
    return false
  }

  return (
    <div>
      <Card title="🧬 3D分子可视化" style={{ marginBottom: 16 }}>
        <Row gutter={16} align="middle">
          <Col span={12}>
            <Input.TextArea
              placeholder="输入分子SMILES (如: CC(=O)N[C@H]1CCC2=CC(=C(C(=C2C3=CC=C(C(=O)C=C13)OC)OC)OC)OC)"
              value={inputSmiles}
              onChange={(e) => setInputSmiles(e.target.value)}
              rows={2}
              style={{ fontFamily: 'monospace' }}
            />
          </Col>
          <Col span={6}>
            <Space>
              <Upload
                accept=".sdf,.mol"
                beforeUpload={handleSdfUpload}
                showUploadList={false}
              >
                <Button icon={<UploadOutlined />}>上传SDF文件</Button>
              </Upload>
              <Button 
                type="primary" 
                icon={<PlayCircleOutlined />}
                onClick={handleVisualize}
              >
                可视化
              </Button>
            </Space>
          </Col>
          <Col span={6}>
            <Space>
              <Button icon={<RotateLeftOutlined />} />
              <Button icon={<RotateRightOutlined />} />
              <Button icon={<ZoomInOutlined />} />
              <Button icon={<ZoomOutOutlined />} />
              <Button icon={<FullscreenOutlined />} />
            </Space>
          </Col>
        </Row>
      </Card>

      <Row gutter={16}>
        <Col span={20}>
          <Card title="分子视图">
            <div 
              ref={containerRef}
              style={{ 
                width: '100%', 
                height: '500px', 
                background: '#1a1a2e',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                borderRadius: '8px',
                color: '#666'
              }}
            >
              {!moleculeLoaded ? (
                <div style={{ textAlign: 'center' }}>
                  <p style={{ fontSize: '48px', margin: 0 }}>🧪</p>
                  <p>请输入SMILES或上传SDF文件进行可视化</p>
                </div>
              ) : (
                <div style={{ width: '100%', height: '100%', color: '#fff', padding: '20px' }}>
                  <p>分子已加载: {inputSmiles.substring(0, 50)}...</p>
                  <p style={{ fontSize: '12px', color: '#999' }}>3D视图渲染区域</p>
                </div>
              )}
            </div>
          </Card>
        </Col>

        <Col span={4}>
          <Card title="显示模式" size="small" style={{ marginBottom: 16 }}>
            <Select
              value={displayMode}
              onChange={setDisplayMode}
              style={{ width: '100%' }}
              options={displayModes}
            />
          </Card>

          <Card title="显示选项" size="small" style={{ marginBottom: 16 }}>
            <Space direction="vertical" style={{ width: '100%' }}>
              <Button 
                type={showWater ? 'primary' : 'default'}
                onClick={() => setShowWater(!showWater)}
                block
              >
                显示水分子
              </Button>
              <Button block>显示氢键</Button>
              <Button block>显示π-π堆积</Button>
              <Button block>显示盐桥</Button>
            </Space>
          </Card>

          <Card title="选择残基" size="small">
            <Select
              mode="multiple"
              value={selectedResidues}
              onChange={setSelectedResidues}
              style={{ width: '100%' }}
              placeholder="选择口袋残基"
              options={sampleResidues.map(r => ({ value: r, label: r }))}
            />
            <div style={{ marginTop: 8 }}>
              {selectedResidues.map(r => (
                <Tag key={r} color="blue">{r}</Tag>
              ))}
            </div>
          </Card>
        </Col>
      </Row>

      {ligandInfo && (
        <Row gutter={16} style={{ marginTop: 16 }}>
          <Col span={8}>
            <Card title="配体信息" size="small">
              <p><strong>SMILES:</strong> {ligandInfo.smiles.substring(0, 30)}...</p>
              <p><strong>分子量:</strong> {ligandInfo.mw}</p>
              <p><strong>LogP:</strong> {ligandInfo.logp}</p>
            </Card>
          </Col>
          <Col span={8}>
            <Card title="分子性质" size="small">
              <p><strong>可旋转键:</strong> {ligandInfo.rotatableBonds}</p>
              <p><strong>氢键供体:</strong> {ligandInfo.hbd}</p>
              <p><strong>氢键受体:</strong> {ligandInfo.hba}</p>
            </Card>
          </Col>
          <Col span={8}>
            <Card title="显示设置" size="small">
              <p><strong>显示模式:</strong> {displayMode}</p>
              <p><strong>显示水分子:</strong> {showWater ? '是' : '否'}</p>
              <p><strong>选中残基:</strong> {selectedResidues.length}个</p>
            </Card>
          </Col>
        </Row>
      )}
    </div>
  )
}

export default VisualizationPage
