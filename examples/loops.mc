// Comprehensive Test (no functions)
// File: loops_and_ops.mc

// 1. Test global declarations and constant folding
int x = 10 * 2;  // This should be folded to 'x = 20'
int y = 0;
int sum = 0;

// 2. Test a 'while' loop
// This loop should run 3 times (for y = 0, 1, 2)
while (y < 3) {
    sum = sum + x; // Add 20 each time (20, 40, 60)
    y = y + 1;
}

// After this, 'sum' should be 60.
print(sum); // Should print 60


// 3. Test a 'for' loop
// This loop will run 4 times (for i = 0, 1, 2, 3)
int i;
int j;
int for_sum = 0;
for (i = 0; i < 4; i = i + 1) {
  while(j < 3){
    j = j + 1;
    for_sum = for_sum + 10;
  }
}
// 'for_sum' should be 40.
print(for_sum); // Should print 40


// 4. Test 'if-else' logic
int final_val;
if (sum > for_sum) {
    // This block should execute (60 > 40)
    final_val = sum - for_sum; // 60 - 40 = 20
} else {
    // This block should not execute
    final_val = 0;
}

print(final_val); // Should print 20