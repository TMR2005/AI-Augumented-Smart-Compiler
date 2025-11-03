// File: pressure_test.mc
// This file is designed to create high register pressure
// that our C-optimizer cannot solve, forcing an LLM call.

// 1. Initialize 9 variables.
int v1 = 1;
int v2 = 2;
int v3 = 3;
int v4 = 4;
int v5 = 5;
int v6 = 6;
int v7 = 7;
int v8 = 8;
int v9 = 9;
int y = 0;

// 2. Use a loop. This acts as an "optimization barrier."
// Your C-optimizer's propagation pass correctly stops at labels,
// so it cannot know the final values of v1-v9 after this loop.
// It only knows they are "live" and have *some* value.
while (y < 2) {
    v1 = v1 + 1;
    v2 = v2 + v1;
    v3 = v3 + v2;
    v4 = v4 + v3;
    v5 = v5 + v4;
    v6 = v6 + v5;
    v7 = v7 + v6;
    v8 = v8 + v7;
    v9 = v9 + v8;
    y = y + 1;
}

// 3. --- HIGH PRESSURE BLOCK ---
// At this point, the compiler knows v1, v2, v3, v4, v5,
// v6, v7, v8, and v9 are all "live" (will be used).
// This creates a max register pressure of 9.

int r1 = v1 + v2;
int r2 = v3 + v4;
int r3 = v5 + v6;
int r4 = v7 + v8;
int r5 = v9 + v1;
int r6 = v2 + v3;
int r7 = v4 + v5;
int r8 = v6 + v7;
int r9 = v8 + v9;

// 4. The "Pressure Point"
// To calculate 'final_sum', all 9 variables (r1-r9)
// must be live at the same time.
// Your analyzer will report: max_pressure = 9
int final_sum = r1 + r2 + r3 + r4 + r5 + r6 + r7 + r8 + r9;

print(final_sum);