// llm_helper.h
#ifndef LLM_HELPER_H
#define LLM_HELPER_H

// This include is needed because llm_optimize_tac returns a TACInstruction
#include "tac_serializer.h"

/**
 * @brief Calls the verified Python worker to optimize TAC for register pressure.
 * @param head The head of the unoptimized TAC list.
 * @return A new TACInstruction list if successful and verified, otherwise NULL.
 */
TACInstruction* llm_optimize_tac(TACInstruction *head, const char *provider, int budget);

/**
 * @brief Calls the verified Python worker to get a human-readable analysis of a syntax error.
 * @param line The line number of the error.
 * @param error The generic error message (e.g., "syntax error").
 * @param token The token the parser failed on.
 * @return A dynamically allocated string with the AI's explanation, or NULL on failure.
 *         The caller is responsible for freeing this string.
 */
char* llm_analyze_error(int line, const char* error, const char* token);

#endif // LLM_HELPER_H