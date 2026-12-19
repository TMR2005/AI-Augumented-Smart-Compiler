int heat = 18;
int on = 1;
int cycles = 0;
while (cycles < 14) {
    if (heat > 25) { on = 0; }
    if (heat < 19) { on = 1; }
    if (on) { heat = heat + 3; }
    else { heat = heat - 2; }
    cycles = cycles + 1;
}
print(heat);
print(on);
