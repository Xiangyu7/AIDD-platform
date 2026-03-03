FROM python:3.9-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists

COPY services/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/ ./services/
COPY ligand_preprocessor.py ./ligand_preprocessor.py
COPY protein_pocket_preparer.py ./protein_pocket_preparer.py
COPY admet_predictor.py ./admet_predictor.py
COPY affinity_predictor.py ./affinity_predictor.py
COPY smiles_generator.py ./smiles_generator.py
COPY diffusion_generator.py ./diffusion_generator.py
COPY iterative_optimizer.py ./iterative_optimizer.py

EXPOSE 8001

CMD ["uvicorn", "services.service_preprocess:app", "--host", "0.0.0.0", "--port", "8001"]
