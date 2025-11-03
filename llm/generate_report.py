#!/usr/bin/env python3
from pathlib import Path
import json

def generate_report():
    benchmark_dir = Path("results/benchmark")
    results = []
    
    for unopt_file in sorted(benchmark_dir.glob("*_unopt.tac")):
        basename = unopt_file.stem.replace("_unopt", "")
        opt_file = benchmark_dir / f"{basename}_opt.tac"
        
        if not opt_file.exists():
            continue
        
        with open(unopt_file) as f:
            unopt_lines = len([l for l in f if l.strip()])
        
        with open(opt_file) as f:
            opt_lines = len([l for l in f if l.strip()])
        
        reduction = unopt_lines - opt_lines
        percent = (reduction / unopt_lines * 100) if unopt_lines > 0 else 0
        
        results.append({
            "test": basename,
            "unopt": unopt_lines,
            "opt": opt_lines,
            "reduction": reduction,
            "percent": percent
        })
    
    # Generate Markdown report
    with open("results/OPTIMIZATION_REPORT.md", "w") as f:
        f.write("# LLM-Based TAC Optimization Report\n\n")
        f.write("**Model**: TinyLlama 1.1B Chat\n\n")
        
        f.write("## Summary\n\n")
        total_unopt = sum(r["unopt"] for r in results)
        total_opt = sum(r["opt"] for r in results)
        total_reduction = total_unopt - total_opt
        avg_percent = (total_reduction / total_unopt * 100) if total_unopt > 0 else 0
        
        f.write(f"- **Total Instructions (Unoptimized)**: {total_unopt}\n")
        f.write(f"- **Total Instructions (Optimized)**: {total_opt}\n")
        f.write(f"- **Total Reduction**: {total_reduction} ({avg_percent:.1f}%)\n\n")
        
        f.write("## Detailed Results\n\n")
        f.write("| Test | Unoptimized | Optimized | Reduction | Percent |\n")
        f.write("|------|-------------|-----------|-----------|----------|\n")
        
        for r in sorted(results, key=lambda x: x["percent"], reverse=True):
            f.write(f"| {r['test']} | {r['unopt']} | {r['opt']} | "
                   f"{r['reduction']} | {r['percent']:.1f}% |\n")
    
    print("\n✅ Report generated: results/OPTIMIZATION_REPORT.md")

if __name__ == "__main__":
    generate_report()