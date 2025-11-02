#ifndef PRESSURE_ANALYZER_H
#define PRESSURE_ANALYZER_H

#include "ir_gen.h"

/**
 * @brief Analyzes the maximum register pressure of a TAC list.
 *
 * This function performs a simple liveness analysis to find the
 * maximum number of temporary variables ('t' variables)
 * that are "live" at any single point in the code.
 *
 * @param head The head of the TAC instruction list.
 * @return The maximum number of live temporaries.
 */
int analyze_max_register_pressure(TACInstruction *head);

#endif // PRESSURE_ANALYZER_H
