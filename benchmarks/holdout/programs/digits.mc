int value = 70839;
int reverse = 0;
int checksum = 0;
while (value > 0) {
    int rest = value / 10;
    int digit = value - rest * 10;
    reverse = reverse * 10 + digit;
    checksum = checksum + digit;
    value = rest;
}
print(reverse);
print(checksum);
