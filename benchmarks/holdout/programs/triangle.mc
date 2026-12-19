int row = 1;
int count = 0;
while (row < 7) {
    int col = 0;
    while (col < row) {
        count = count + row * col;
        col = col + 1;
    }
    print(count);
    row = row + 1;
}
