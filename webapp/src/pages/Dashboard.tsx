import { useState, useEffect } from 'react'
import { Row, Col, Table, Tag, Button, Progress } from 'antd'
import { ExperimentOutlined, CheckCircleOutlined, ClockCircleOutlined, SyncOutlined, CloseCircleOutlined } from '@ant-design/icons'
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts'
import { getJobs, deleteAllJobs } from '../api/pipeline'

const COLORS = ['#38ef7d', '#667eea', '#f5576c', '#ffc107']

function Dashboard() {
  const [jobs, setJobs] = useState<any[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadJobs()
    const interval = setInterval(loadJobs, 30000)
    return () => clearInterval(interval)
  }, [])

  const loadJobs = async () => {
    setLoading(true)
    try {
      const data = await getJobs()
      setJobs(data.jobs || [])
    } catch (error) {
      console.error('Failed to load jobs:', error)
    } finally {
      setLoading(false)
    }
  }

  const completedCount = jobs.filter(j => j.status === 'completed').length
  const runningCount = jobs.filter(j => j.status === 'running').length
  const failedCount = jobs.filter(j => j.status === 'failed').length
  
  const statusData = [
    { name: '已完成', value: completedCount, icon: '✓' },
    { name: '运行中', value: runningCount, icon: '⟳' },
    { name: '失败', value: failedCount, icon: '✕' },
  ].filter(d => d.value > 0)

  const recentJobs = jobs.slice(0, 5)

  const columns = [
    {
      title: '任务ID',
      dataIndex: 'job_id',
      key: 'job_id',
      render: (text: string) => <span style={{ fontWeight: 500, color: '#667eea' }}>{text}</span>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const config: any = {
          completed: { color: '#38ef7d', bg: '#d4edda', icon: <CheckCircleOutlined /> },
          running: { color: '#667eea', bg: '#cce5ff', icon: <SyncOutlined spin /> },
          failed: { color: '#f5576c', bg: '#f8d7da', icon: '✕' },
          pending: { color: '#ffc107', bg: '#fff3cd', icon: <ClockCircleOutlined /> },
        }
        const c = config[status] || config.pending
        return (
          <Tag style={{ background: c.bg, color: c.color, border: 'none', padding: '4px 12px', borderRadius: '20px' }}>
            {c.icon} {status}
          </Tag>
        )
      },
    },
    {
      title: '进度',
      dataIndex: 'progress',
      key: 'progress',
      render: (progress: number, record: any) => (
        <div style={{ width: 100 }}>
          <Progress 
            percent={progress} 
            size="small" 
            strokeColor={record.status === 'completed' ? '#38ef7d' : '#667eea'}
            showInfo={false}
          />
          <span style={{ fontSize: 12, color: '#718096' }}>{progress.toFixed(0)}%</span>
        </div>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (text: string) => <span style={{ color: '#718096' }}>{new Date(text).toLocaleString()}</span>,
    },
  ]

  return (
    <div className="fade-in">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 className="page-title">🧪 AIDD 控制台</h1>
          <p className="page-subtitle">AI驱动的分子生成与药物发现平台</p>
        </div>
        <Button 
          danger 
          icon={<CloseCircleOutlined />}
          onClick={async () => {
            if (window.confirm('确定要清空所有任务吗？此操作不可恢复！')) {
              try {
                await deleteAllJobs()
                setJobs([])
              } catch (error) {
                console.error('Failed to delete jobs:', error)
              }
            }
          }}
        >
          清空全部
        </Button>
      </div>

      <Row gutter={24} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <div className="metric-card">
            <div className="metric-value">{jobs.length}</div>
            <div className="metric-label">总任务数</div>
          </div>
        </Col>
        <Col span={6}>
          <div className="metric-card">
            <div className="metric-value" style={{ color: '#38ef7d' }}>{completedCount}</div>
            <div className="metric-label">已完成</div>
          </div>
        </Col>
        <Col span={6}>
          <div className="metric-card">
            <div className="metric-value" style={{ color: '#667eea' }}>{runningCount}</div>
            <div className="metric-label">运行中</div>
          </div>
        </Col>
        <Col span={6}>
          <div className="metric-card">
            <div className="metric-value" style={{ color: '#f5576c' }}>{failedCount}</div>
            <div className="metric-label">失败</div>
          </div>
        </Col>
      </Row>

      <Row gutter={24}>
        <Col span={16}>
          <div className="section-card">
            <div className="section-title">
              <ExperimentOutlined style={{ color: '#667eea' }} />
              最近任务
            </div>
            <Table
              dataSource={recentJobs}
              columns={columns}
              rowKey="job_id"
              pagination={false}
              size="middle"
            />
          </div>
        </Col>
        <Col span={8}>
          <div className="section-card">
            <div className="section-title">
              📊 任务状态分布
            </div>
            {statusData.length > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={statusData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={90}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {statusData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ textAlign: 'center', padding: 40, color: '#718096' }}>
                <ExperimentOutlined style={{ fontSize: 48, marginBottom: 16 }} />
                <p>暂无任务数据</p>
              </div>
            )}
            <div style={{ display: 'flex', justifyContent: 'center', gap: 16, flexWrap: 'wrap' }}>
              {statusData.map((item, idx) => (
                <div key={idx} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <div style={{ width: 12, height: 12, borderRadius: '50%', background: COLORS[idx] }} />
                  <span style={{ fontSize: 12, color: '#718096' }}>{item.name}: {item.value}</span>
                </div>
              ))}
            </div>
          </div>
        </Col>
      </Row>
    </div>
  )
}

export default Dashboard
