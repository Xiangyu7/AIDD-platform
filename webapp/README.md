# AIDD Platform Web Application

## Project Setup

### Prerequisites
- Node.js >= 18.0
- npm or yarn
- Python >= 3.9 (for backend services)

### Installation

```bash
# Install frontend dependencies
cd webapp
npm install

# Install backend dependencies
cd ../services
pip install -r requirements.txt
```

### Running the Application

#### Development Mode
```bash
# Start backend services (in separate terminals)
cd services
python service_preprocess.py  # Port 8001
python service_inference.py  # Port 8002
python service_generation.py # Port 8003
python service_orchestration.py # Port 8004

# Start frontend
cd webapp
npm run dev
```

#### Production Mode
```bash
# Using Docker
docker-compose up --build
```

## Project Structure

```
AIDD/
├── services/                 # FastAPI Backend Services
│   ├── service_preprocess.py    # Port 8001
│   ├── service_inference.py     # Port 8002
│   ├── service_generation.py   # Port 8003
│   ├── service_orchestration.py # Port 8004
│   ├── requirements.txt
│   └── Dockerfile
│
├── webapp/                   # React Frontend
│   ├── src/
│   │   ├── components/       # Reusable Components
│   │   ├── pages/           # Page Components
│   │   ├── api/             # API Integration
│   │   ├── context/         # React Context
│   │   ├── hooks/           # Custom Hooks
│   │   └── utils/           # Utility Functions
│   ├── public/
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
│
├── docker-compose.yml       # Docker Compose Configuration
├── .env.example             # Environment Variables Template
└── README.md
```

## API Documentation

### Service Endpoints

#### Preprocess Service (Port 8001)
- `GET /` - Service health check
- `GET /health` - Detailed health status
- `POST /ligand/prepare` - Prepare ligand (standardize, add hydrogens)
- `POST /protein/prepare` - Prepare protein (fix, add hydrogens, find pockets)
- `POST /batch/ligands` - Batch ligand preparation

#### Inference Service (Port 8002)
- `GET /` - Service health check
- `GET /health` - Detailed health status
- `POST /predict/admet` - Predict ADMET properties
- `POST /predict/affinity` - Predict binding affinity
- `POST /batch/admet` - Batch ADMET prediction

#### Generation Service (Port 8003)
- `GET /` - Service health check
- `GET /health` - Detailed health status
- `POST /generate/smiles` - Generate molecules using diffusion model
- `POST /generate/conditional` - Condition-based generation
- `POST /modify/r_group` - R-group modification
- `POST /modify/scaffold_hopping` - Scaffold hopping

#### Orchestration Service (Port 8004)
- `GET /` - Service health check
- `GET /health` - Detailed health status
- `POST /pipeline/run` - Start pipeline
- `GET /pipeline/status/{job_id}` - Get job status
- `GET /pipeline/jobs` - List all jobs
- `DELETE /pipeline/jobs/{job_id}` - Delete job
- `POST /pipeline/cancel/{job_id}` - Cancel job

## Configuration

### Environment Variables

Create a `.env` file in the root directory:

```env
# Backend Services
PREPROCESS_URL=http://localhost:8001
INFERENCE_URL=http://localhost:8002
GENERATION_URL=http://localhost:8003
ORCHESTRATION_URL=http://localhost:8004

# Optional: Redis for job management
REDIS_URL=redis://localhost:6379

# Optional: Database
DATABASE_URL=postgresql://user:password@localhost:5432/aidd
```

### Pipeline Configuration

Default pipeline parameters:
- `num_samples`: 50 (number of molecules to generate)
- `max_iterations`: 3 (optimization iterations)
- `affinity_weight`: 0.7 (binding affinity importance)
- `qed_weight`: 0.2 (drug-likeness importance)
- `toxicity_weight`: -0.3 (toxicity penalty)
- `target_affinity`: null (target binding affinity in kcal/mol)

## Development

### Adding New Features

1. Backend: Add new endpoints to existing services or create new services
2. Frontend: Add new components in `webapp/src/components/`
3. API: Update `webapp/src/api/` with new API calls

### Testing

```bash
# Backend tests
cd services
pytest

# Frontend tests
cd webapp
npm test
```

## Deployment

### Docker Deployment

```bash
# Build and run all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### Kubernetes Deployment

```bash
# Apply Kubernetes manifests
kubectl apply -f k8s/
```

## License

MIT License
