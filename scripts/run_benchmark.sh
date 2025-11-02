#!/bin/bash

echo "╔══════════════════════════════════════════════════════╗"
echo "║     MiniC-LLM Optimization Benchmark Suite          ║"
echo "╚══════════════════════════════════════════════════════╝"
echo

EXAMPLES="examples"
RESULTS="results/benchmark"
mkdir -p "$RESULTS"

total_unopt=0
total_opt=0

for testfile in "$EXAMPLES"/*.mc; do
    [ -e "$testfile" ] || continue
    
    basename=$(basename "$testfile" .mc)
    echo "┌─ Testing: $basename"
    
    # Compile to TAC
    ./compiler "$testfile" > /dev/null 2>&1
    
    if [ ! -f "results/unoptimized_TAC.txt" ]; then
        echo "└─ ❌ Compilation failed"
        continue
    fi
    
    cp results/unoptimized_TAC.txt "$RESULTS/${basename}_unopt.tac"
    unopt=$(wc -l < "$RESULTS/${basename}_unopt.tac")
    
    # LLM Optimize
    python3 llm/llm_optimizer.py \
        --input "$RESULTS/${basename}_unopt.tac" \
        --output "$RESULTS/${basename}_opt.tac" \
        > /dev/null 2>&1
    
    opt=$(wc -l < "$RESULTS/${basename}_opt.tac")
    reduction=$((unopt - opt))
    percent=$(awk "BEGIN {printf \"%.1f\", 100*$reduction/$unopt}")
    
    echo "│  Unoptimized:  $unopt instructions"
    echo "│  Optimized:    $opt instructions"
    echo "└─ Reduction:   $reduction ($percent%)"
    echo
    
    total_unopt=$((total_unopt + unopt))
    total_opt=$((total_opt + opt))
done

# Summary
total_reduction=$((total_unopt - total_opt))
total_percent=$(awk "BEGIN {printf \"%.1f\", 100*$total_reduction/$total_unopt}")

echo "╔══════════════════════════════════════════════════════╗"
echo "║                 FINAL RESULTS                        ║"
echo "╠══════════════════════════════════════════════════════╣"
echo "║ Total Unoptimized:   $total_unopt instructions"
echo "║ Total Optimized:     $total_opt instructions"
echo "║ Total Reduction:     $total_reduction ($total_percent%)"
echo "╚══════════════════════════════════════════════════════╝"

# Generate report
python3 llm/generate_report.py