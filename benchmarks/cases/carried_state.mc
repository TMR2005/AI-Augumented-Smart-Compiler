// Nine loop-carried values compete with the induction variable.
int a = 1;
int b = 2;
int c = 3;
int d = 4;
int e = 5;
int f = 6;
int g = 7;
int h = 8;
int i = 9;
int n = 0;
while (n < 4) {
    a = a + n;
    b = b + n;
    c = c + n;
    d = d + n;
    e = e + n;
    f = f + n;
    g = g + n;
    h = h + n;
    i = i + n;
    n = n + 1;
}
print(a + b + c + d + e + f + g + h + i);
