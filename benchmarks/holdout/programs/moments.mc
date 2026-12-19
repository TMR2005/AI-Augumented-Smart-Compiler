int n = 1;
int sx = 0;
int sy = 0;
int xx = 0;
int yy = 0;
int xy = 0;
int total = 0;
while (n < 12) {
    int x = n * 2 - 5;
    int y = n * n - 3;
    int dx = x * x;
    int dy = y * y;
    int cross = x * y;
    sx = sx + x;
    sy = sy + y;
    xx = xx + dx;
    yy = yy + dy;
    xy = xy + cross;
    total = total + dx + dy;
    n = n + 1;
}
print(11 * xy - sx * sy);
print(xx);
print(yy);
print(total);
