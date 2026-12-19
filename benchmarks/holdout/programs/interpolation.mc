int step = 0;
int total = 0;
while (step < 9) {
    int left = 8 - step;
    int a = left * 12;
    int b = step * 20;
    int c = left * 33;
    int d = step * 10;
    int e = left * 42;
    int f = step * 26;
    int g = left * 4;
    int h = step * 28;
    int red = (a + b) / 8;
    int green = (c + d) / 8;
    int blue = (e + f) / 8;
    int alpha = (g + h) / 8;
    total = total + (red + green + blue) * alpha;
    step = step + 1;
}
print(total);
