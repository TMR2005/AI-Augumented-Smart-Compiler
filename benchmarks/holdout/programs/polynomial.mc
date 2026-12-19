int x = 1;
while (x < 5) {
    int square = x * x;
    int cube = x * square;
    int fourth = square * square;
    int fifth = cube * square;
    int sixth = cube * cube;
    int seventh = fourth * cube;
    int eighth = fourth * fourth;
    int ninth = fifth * fourth;
    int tenth = fifth * fifth;
    int odd = x - cube + fifth - seventh + ninth;
    int even = square - fourth + sixth - eighth + tenth;
    print(odd - even);
    x = x + 1;
}
