int a = 5;
int b = a;     // Opportunity 1: Copy Propagation (b should become 5)

// Opportunity 2: Dead Code Elimination
// This 'if' block and its contents should be completely removed
// because the condition is a constant 0 (false).
if (0) {
    b = 100; // This assignment is "dead" and should never run.
}

// Opportunity 3: Constant Folding
// The optimizer should know 'b' is still 5 and calculate the result.
int result = b + 10; // Should resolve to: result = 5 + 10 -> 15

print(result);