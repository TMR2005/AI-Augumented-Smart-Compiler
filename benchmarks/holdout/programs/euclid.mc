int a = 252;
int b = 105;
while (a > 0) {
    if (a > b) { a = a - b; }
    else {
        if (b > a) { b = b - a; }
        else { a = 0; }
    }
}
print(b);
