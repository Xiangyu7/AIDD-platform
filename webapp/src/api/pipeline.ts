const getBaseUrl = () => {
  return ''
}

const ORCHESTRATION_URL = getBaseUrl()

console.log('API Base URL:', ORCHESTRATION_URL)

export const runPipelineUpload = async (data: any) => {
  const formData = new FormData()
  
  if (data.protein_pdb) {
    const blob = new Blob([data.protein_pdb], { type: 'text/plain' })
    formData.append('protein_pdb', blob, 'protein.pdb')
  }
  
  if (data.reference_ligand_sdf) {
    const blob = new Blob([data.reference_ligand_sdf], { type: 'text/plain' })
    formData.append('reference_ligand_sdf', blob, 'ligand.sdf')
  }
  
  if (data.reference_ligand_smiles) {
    formData.append('reference_ligand_smiles', data.reference_ligand_smiles)
  }
  
  if (data.pocket_center) {
    formData.append('pocket_center_x', String(data.pocket_center[0] || ''))
    formData.append('pocket_center_y', String(data.pocket_center[1] || ''))
    formData.append('pocket_center_z', String(data.pocket_center[2] || ''))
  }
  
  if (data.config) {
    formData.append('num_samples', String(data.config.num_samples || 50))
    formData.append('max_iterations', String(data.config.max_iterations || 10))
    formData.append('affinity_weight', String(data.config.affinity_weight || 0.7))
    formData.append('qed_weight', String(data.config.qed_weight || 0.2))
    formData.append('toxicity_weight', String(data.config.toxicity_weight || -0.3))
    if (data.config.target_affinity) {
      formData.append('target_affinity', String(data.config.target_affinity))
    }
    if (data.config.admet_thresholds) {
      formData.append('admet_thresholds', JSON.stringify(data.config.admet_thresholds))
    }
    formData.append('stop_early', String(data.config.stop_early !== false))
  }
  
  const response = await fetch(`${ORCHESTRATION_URL}/pipeline/run/upload`, {
    method: 'POST',
    body: formData,
  })
  
  if (!response.ok) {
    throw new Error(`Error: ${response.status}`)
  }
  
  return response.json()
}

export const runPipeline = async (data: any) => {
  const response = await fetch(`${ORCHESTRATION_URL}/pipeline/run`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })
  
  if (!response.ok) {
    throw new Error(`Error: ${response.status}`)
  }
  
  return response.json()
}

export const getJobStatus = async (jobId: string) => {
  const response = await fetch(`${ORCHESTRATION_URL}/pipeline/status/${jobId}`)
  
  if (!response.ok) {
    throw new Error(`Error: ${response.status}`)
  }
  
  return response.json()
}

export const getJobs = async (status?: string) => {
  const url = status 
    ? `${ORCHESTRATION_URL}/pipeline/jobs?status=${status}`
    : `${ORCHESTRATION_URL}/pipeline/jobs`
  
  const response = await fetch(url)
  
  if (!response.ok) {
    throw new Error(`Error: ${response.status}`)
  }
  
  return response.json()
}

export const deleteJob = async (jobId: string) => {
  const response = await fetch(`${ORCHESTRATION_URL}/pipeline/jobs/${jobId}`, {
    method: 'DELETE',
  })
  
  if (!response.ok) {
    throw new Error(`Error: ${response.status}`)
  }
  
  return response.json()
}

export const deleteAllJobs = async () => {
  const response = await fetch(`${ORCHESTRATION_URL}/pipeline/jobs`, {
    method: 'DELETE',
  })
  
  if (!response.ok) {
    throw new Error(`Error: ${response.status}`)
  }
  
  return response.json()
}

export const cancelJob = async (jobId: string) => {
  const response = await fetch(`${ORCHESTRATION_URL}/pipeline/cancel/${jobId}`, {
    method: 'POST',
  })
  
  if (!response.ok) {
    throw new Error(`Error: ${response.status}`)
  }
  
  return response.json()
}

export const getDefaultConfig = async () => {
  const response = await fetch(`${ORCHESTRATION_URL}/pipeline/config/default`)
  
  if (!response.ok) {
    throw new Error(`Error: ${response.status}`)
  }
  
  return response.json()
}

export const checkHealth = async () => {
  const response = await fetch(`${ORCHESTRATION_URL}/health`)
  return response.json()
}
