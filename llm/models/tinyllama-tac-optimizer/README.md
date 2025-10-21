# MiniC Compiler with LLM-based TAC Optimizer

This project is a C-based compiler for a simple language called "MiniC". It also includes an experimental component to fine-tune a Large Language Model (TinyLlama 1.1B) to perform Three-Address Code (TAC) optimizations.

## Project Status

* **MiniC Compiler:** The C-based compiler (`src/`) is functional.
* **LLM Optimizer:** ⚠️ **Experimental.** This is a work-in-progress to explore the feasibility of using LLMs for compiler optimization. The current scripts and data are set up, but further work on data quality and training is needed to produce a consistently functional optimizer.

## Project Structure

```
MiniC/
│
├── src/                # Source code for the C compiler (Lex, Yacc)
├── examples/           # Example .mc files to test the compiler
│
├── llm/
│   ├── prompts/        # Source data for training the LLM
│   │   ├── finetuning_dataset.jsonl
│   │   └── reviewed_examples.jsonl
│   │
│   ├── training_data/  # Generated .jsonl files (ignored by .gitignore)
│   └── models/         # Trained LoRA models (ignored by .gitignore)
│
├── create_training_data.py # Script to process /llm/prompts/ into /llm/training_data/
├── finetune_tinyllama.py   # Script to fine-tune the TinyLlama model
├── llm_optimizer.py        # Script to load a trained model and run inference
│
└── .gitignore            # Specifies which files/folders to ignore
```

## Setup & Dependencies

You will need two separate environments: one for the C compiler and one for the Python-based LLM tools.

### 1. C Compiler Dependencies

You'll need `flex`, `bison`, and `gcc` (or a `make` utility).

```bash
# On Ubuntu/Debian
sudo apt-get update
sudo apt-get install flex bison build-essential
```

### 2. Python LLM Dependencies

It's highly recommended to use a Python virtual environment.

```bash
# 1. Create a virtual environment
python3 -m venv venv

# 2. Activate it
source venv/bin/activate

# 3. Install the required libraries
pip install torch transformers peft trl datasets bitsandbytes accelerate
```
*(Alternatively, you can create a `requirements.txt` file with the library names and run `pip install -r requirements.txt`)*

## How to Run

### Part 1: Running the C Compiler

1.  **Build the compiler:**
    ```bash
    make
    ```
    *(If `make` isn't set up, you can compile manually):*
    ```bash
    bison -d src/y.y
    flex src/l.l
    gcc y.tab.c lex.yy.c -o MiniC_Compiler
    ```

2.  **Run the compiler:**
    ```bash
    # This will compile the test file and output its TAC/assembly
    ./MiniC_Compiler < examples/test.mc
    ```

### Part 2: Training & Running the LLM Optimizer

This process is broken into three steps: Data Preparation, Training, and Inference.

#### Step 1: Prepare the Training Data
Run the `create_training_data.py` script to convert the source prompts into the format required by the trainer.

```bash
python3 create_training_data.py
```
This will read from `llm/prompts/` and create new `tinyllama_train.jsonl` and `tinyllama_val.jsonl` files in `llm/training_data/`.

#### Step 2: Fine-Tune the Model (Requires GPU)
This step is computationally expensive and is **highly recommended** to run on a service with a powerful GPU, such as **Google Colab**.

The `finetune_tinyllama.py` script is set up to:
1.  Load the base `TinyLlama/TinyLlama-1.1B-Chat-v1.0` model.
2.  Use 4-bit quantization (QLoRA) to save memory.
3.  Load the training/validation data from `llm/training_data/`.
4.  Train the model for 3 epochs.
5.  Save the resulting LoRA adapter to `llm/models/tinyllama-tac-optimizer`.

#### Step 3: Test the Trained Model (Inference)
Once you have a trained model saved in the `llm/models/` directory, you can test it using the `llm_optimizer.py` script.

1.  Open `llm_optimizer.py` and change the `unoptimized_tac` variable to your test case.
2.  Run the script from the **root project folder (`MiniC/`)**:

    ```bash
    python3 llm/llm_optimizer.py
    ```
The script will load the base TinyLlama model, apply your trained LoRA adapter, and print the model's optimized output.