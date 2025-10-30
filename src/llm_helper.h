#ifndef LLM_HELPER_H
#define LLM_HELPER_H

#include "ir_gen.h" // We need the TACInstruction struct

/**
 * @brief Optimizes a TAC list by sending it to the persistent Python server.
 *
 * This function serializes the TAC, sends it via HTTP to http://127.0.0.1:5000/optimize,
 * and deserializes the optimized TAC response.
 *
 * @param head The head of the unoptimized TAC instruction list.
 * @return A new head for the optimized TAC list.
 * If optimization fails, it prints an error and returns the *original* unoptimized list.
 *
 * @note The caller is responsible for freeing the original list (if the
 * optimization is successful) and the new list.
 */
TACInstruction* llm_optimize_tac(TACInstruction *head);

#endif // LLM_HELPER_H

