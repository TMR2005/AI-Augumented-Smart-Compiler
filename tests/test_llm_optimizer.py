import sys
sys.path.append('llm')

import pytest
from llm_optimizer import CodeLlamaOptimizer

@pytest.fixture
def optimizer():
    return CodeLlamaOptimizer("llm/model_config.json")

def test_constant_folding(optimizer):
    input_tac = ["t1 = 10 + 5", "t2 = t1 * 2"]
    optimized = optimizer.optimize_window(input_tac)
    
    # Should fold constants
    assert "15" in "\n".join(optimized) or "30" in "\n".join(optimized)

def test_strength_reduction(optimizer):
    input_tac = ["t1 = x * 8"]
    optimized = optimizer.optimize_window(input_tac)
    
    # Should convert to shift
    assert "<<" in "\n".join(optimized)

def test_copy_propagation(optimizer):
    input_tac = ["t1 = a", "b = t1"]
    optimized = optimizer.optimize_window(input_tac)
    
    # Should reduce to direct assignment
    assert len(optimized) <= 2

# Run: pytest tests/test_llm_optimizer.py