// This program is designed to create high register pressure.
// All 10 of these variables are "live" at the same time.
int a = 1;
int b = 2;
int c = 3;
int d = 4;
int e = 5;
int f = 6;
int g = 7;
int h = 8;
int i = 9;
int j = 10;

// Now, we perform a complex calculation that uses all of them.
// A simple compiler will need many temporary registers for 
// each intermediate step.
int result;
result = (a + b) * (c + d) + (e + f) * (g + h) + (i + j);

// The answer is: (3 * 7) + (11 * 15) + 19 = 21 + 165 + 19 = 205
print(result);