// File: syntax_error.mc

int x = 10;

// This block is missing a semicolon
while (x > 0) {
  print(x)  // <-- SYNTAX ERROR: Missing semicolon
  x = x - 1;
}

int y = 5;