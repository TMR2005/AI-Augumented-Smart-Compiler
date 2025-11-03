import json
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# --- Configuration ---
DATASET_FILE = "cot_dataset.jsonl" # Your 1750+ CoT examples
INDEX_FILE = "tac_index.faiss"     # Output FAISS index file
DATA_FILE = "tac_data.json"        # Output for our text data
MODEL_NAME = 'all-MiniLM-L6-v2'    # A fast and effective embedding model

# --- 1. Load the Embedding Model ---
print(f"Loading embedding model: {MODEL_NAME}...")
# This model converts your TAC text into 384-dimensional vectors
model = SentenceTransformer(MODEL_NAME)
dimension = 384 # Known dimension for 'all-MiniLM-L6-v2'

# --- 2. Read Your Dataset ---
print(f"Reading dataset: {DATASET_FILE}...")
corpus_inputs = []
corpus_outputs = []
try:
    with open(DATASET_FILE, 'r') as f:
        for line in f:
            data = json.loads(line)
            # We will search using the "input" and retrieve the "output"
            # The "messages" format is: [user_message, assistant_message]
            input_content = data['messages'][0]['content']
            output_content = data['messages'][1]['content']
            
            corpus_inputs.append(input_content)
            corpus_outputs.append(output_content)
except Exception as e:
    print(f"Error reading dataset. Is it in the correct 'messages' format?")
    print(f"Error: {e}")
    exit()

print(f"Loaded {len(corpus_inputs)} examples.")

# --- 3. Embed the Corpus ---
print("Embedding all 'input' TACs. This may take a few minutes...")
# Convert all input TACs into vectors
corpus_embeddings = model.encode(corpus_inputs, show_progress_bar=True)
corpus_embeddings = np.array(corpus_embeddings).astype('float32')

# --- 4. Create and Populate FAISS Index ---
print("Creating FAISS index...")
# IndexFlatL2 is a simple index that performs an exact, fast search
index = faiss.IndexFlatL2(dimension)
index.add(corpus_embeddings) # Add all our vectors to the index

print(f"Index created with {index.ntotal} vectors.")

# --- 5. Save Everything to Disk ---
print(f"Saving index to {INDEX_FILE}...")
faiss.write_index(index, INDEX_FILE)

print(f"Saving text data to {DATA_FILE}...")
# We must save the text data to retrieve it later using the index's ID
with open(DATA_FILE, 'w') as f:
    json.dump({
        "inputs": corpus_inputs,
        "outputs": corpus_outputs
    }, f)

print("\n✅ RAG knowledge base created successfully!")
print(f"Files created: {INDEX_FILE}, {DATA_FILE}")