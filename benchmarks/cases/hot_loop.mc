// Temporary pressure inside the loop is paid on every iteration.
int n = 0;
int sum = 0;
while (n < 10) {
    int a = n + 1;
    int b = n + 2;
    int c = n + 3;
    int d = n + 4;
    int e = n + 5;
    int f = n + 6;
    int g = n + 7;
    int h = n + 8;
    int i = n + 9;
    sum = sum + a + b + c + d + e + f + g + h + i;
    n = n + 1;
}
print(sum);
