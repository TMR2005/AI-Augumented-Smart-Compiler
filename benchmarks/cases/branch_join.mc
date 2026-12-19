// A branch chooses the common input for a mixed reduction.
int x = 2;
while (x < 6) { x = x + 2; }
int y = 0;
if (x > 5) { y = x + 1; } else { y = x - 1; }
int a = y + 1;
int b = y - 1;
int c = y + 2;
int d = y - 2;
int e = y + 3;
int f = y - 3;
int g = y + 4;
int h = y - 4;
int i = y + 5;
int j = y - 5;
int result = a * b + c * d + e * f + g * h + i * j;
print(result);
