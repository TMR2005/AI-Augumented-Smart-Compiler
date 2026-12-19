int row = 1;
int best = 9999;
while (row < 8) {
    int x = row * 3;
    int y = 20 - row;
    int ax = x - 5;
    int ay = y - 8;
    int bx = x - 10;
    int by = y - 17;
    int cx = x - 15;
    int cy = y - 13;
    int dx = x - 20;
    int dy = y - 9;
    int a = ax * ax + ay * ay;
    int b = bx * bx + by * by;
    int c = cx * cx + cy * cy;
    int d = dx * dx + dy * dy;
    if (a < best) { best = a; }
    if (b < best) { best = b; }
    if (c < best) { best = c; }
    if (d < best) { best = d; }
    row = row + 1;
}
print(best);
