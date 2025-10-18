// Comprehensive test for the MiniC compiler

int a = 10;

// This next line should be optimized by constant folding!
// The initial IR will have '10 * 2', but the optimized IR
// should just have '20'.
int b = 10 * 2 + 5; 

int result;

if (a) {
  // This block should execute because 'a' is non-zero
  result = b + a;
} else {
  // This block should not execute
  result = 0;
}

// The final output should be 35 (from 25 + 10)
print(result);