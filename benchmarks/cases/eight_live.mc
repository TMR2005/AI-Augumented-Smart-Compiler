// Boundary case at the allocator's register budget.
int x = 0;
while (x < 2) { x = x + 1; }
int a = x + 1;
int b = x + 2;
int c = x + 3;
int d = x + 4;
int e = x + 5;
int f = x + 6;
int g = x + 7;
int h = x + 8;
print((a + b) * (c + d) + (e + f) * (g + h));
