int a = 0;
int b = 0;
int c = 0;
int d = 0;
int e = 0;
int f = 0;
int g = 0;
int h = 0;
int i = 0;
int n = 0;
while (n < 15) {
    i = h;
    h = g;
    g = f;
    f = e;
    e = d;
    d = c;
    c = b;
    b = a;
    a = n * n;
    n = n + 1;
}
print(a - i);
print(b + c + d + e + f + g + h);
