// llm_helper.c
#include "llm_helper.h"
#include "tac_serializer.h" // We need our serializer/deserializer
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <curl/curl.h>

// A struct to hold the response data from the curl request
struct MemoryStruct {
 char *memory;
 size_t size;
};

// A callback function for curl to write the received data into our struct
static size_t WriteMemoryCallback(void *contents, size_t size, size_t nmemb, void *userp) {
  size_t realsize = size * nmemb;
  struct MemoryStruct *mem = (struct MemoryStruct *)userp;
  char *ptr = realloc(mem->memory, mem->size + realsize + 1);
  if(ptr == NULL) {
    printf("not enough memory (realloc returned NULL)\n");
    return 0;
  }
  mem->memory = ptr;
  memcpy(&(mem->memory[mem->size]), contents, realsize);
  mem->size += realsize;
  mem->memory[mem->size] = 0;
  return realsize;
}

// Helper to find the "optimized_tac" value in the JSON response
static char* parse_json_response(char* response_str, int *verified_status) {
  *verified_status = 0; // Default to not verified

  char *verified_key = "\"verified\": false";
  if (strstr(response_str, verified_key)) {
    *verified_status = -1; 
    return NULL;
  }
  
  verified_key = "\"verified\": true";
  if (strstr(response_str, verified_key)) {
    *verified_status = 1;
  }

  char *key = "\"optimized_tac\": \"";
  char *start = strstr(response_str, key);
  if (!start) return NULL;
  start += strlen(key);
  char *end = strstr(start, "\"");
  if (!end) return NULL;
  
  size_t len = end - start;
  char *result = (char*)malloc(len + 1);
  strncpy(result, start, len);
  result[len] = '\0';
  
  // Un-escape JSON characters
  char* write_ptr = result;
  char* read_ptr = result;
  while (*read_ptr) {
    if (*read_ptr == '\\' && *(read_ptr + 1) == 'n') {
      *write_ptr++ = '\n';
      read_ptr += 2;
    } else if (*read_ptr == '\\' && *(read_ptr + 1) == '"') {
      *write_ptr++ = '"';
      read_ptr += 2;
    } else {
      *write_ptr++ = *read_ptr++;
    }
  }
  *write_ptr = '\0';
  return result;
}

// *** NEW HELPER FUNCTION ***
// Helper to find the "explanation" or "analysis" value in the JSON response
static char* parse_error_json_response(char* response_str) {
    // Try to find "explanation" first
  char *key = "\"explanation\": \"";
  char *start = strstr(response_str, key);
    
    // Fallback to "analysis"
    if (!start) {
        key = "\"analysis\": \"";
        start = strstr(response_str, key);
    }
  if (!start) return NULL;

  start += strlen(key); // Move pointer to the start of the value
  char *end = strstr(start, "\"");
  if (!end) return NULL;
  
  size_t len = end - start;
  char *result = (char*)malloc(len + 1);
  strncpy(result, start, len);
  result[len] = '\0';
  
  // Un-escape JSON characters (like "\n", "\"", etc.)
  char* write_ptr = result;
  char* read_ptr = result;
  while (*read_ptr) {
    if (*read_ptr == '\\' && *(read_ptr + 1) == 'n') {
      *write_ptr++ = '\n';
      read_ptr += 2;
    } else if (*read_ptr == '\\' && *(read_ptr + 1) == '"') {
      *write_ptr++ = '"';
      read_ptr += 2;
    } else if (*read_ptr == '\\' && *(read_ptr + 1) == '\\') {
      *write_ptr++ = '\\';
      read_ptr += 2;
    } else {
      *write_ptr++ = *read_ptr++;
    }
  }
  *write_ptr = '\0';
  return result;
}


// Helper to escape a string for JSON
static char* escape_json_string(const char* input) {
  if (!input) return strdup(""); // Handle NULL input
  char *escaped = malloc(strlen(input) * 2 + 1);
  char *write_ptr = escaped;
  const char *read_ptr = input;
  
  while(*read_ptr) {
    if (*read_ptr == '\n') {
      *write_ptr++ = '\\';
      *write_ptr++ = 'n';
    } else if (*read_ptr == '\r') {
      // ignore
    } else if (*read_ptr == '"') {
      *write_ptr++ = '\\';
      *write_ptr++ = '"';
    } else if (*read_ptr == '\\') {
      *write_ptr++ = '\\';
      *write_ptr++ = '\\';
    } else {
      *write_ptr++ = *read_ptr;
    }
    read_ptr++;
  }
  *write_ptr = '\0';
  return escaped;
}


TACInstruction* llm_optimize_tac(TACInstruction *head) {
  // 1. Serialize our current TAC to a temporary file
  const char *unopt_filename = "results/unoptimized_TAC.txt";
  if (serialize_tac_to_file(head, unopt_filename) != 0) {
    fprintf(stderr, "Failed to serialize TAC for LLM.\n");
    return NULL;
  }
  
  // 2. Read it back into a single string
  FILE *f = fopen(unopt_filename, "rb");
  if (!f) { return NULL; }
  fseek(f, 0, SEEK_END);
  long fsize = ftell(f);
  fseek(f, 0, SEEK_SET);
  char *tac_string = malloc(fsize + 1);
  fread(tac_string, 1, fsize, f);
  fclose(f);
  tac_string[fsize] = 0;

  // 3. Escape the string for JSON
  char* escaped_tac_string = escape_json_string(tac_string);
  free(tac_string);

  // 4. Prepare JSON payload
  const char *json_template = "{\"tac\": \"%s\"}";
  char *json_payload = malloc(strlen(json_template) + strlen(escaped_tac_string) + 1);
  sprintf(json_payload, json_template, escaped_tac_string);
  free(escaped_tac_string);

  // 5. Send to server with libcurl
  CURL *curl = curl_easy_init();
  struct MemoryStruct chunk = {0};
  chunk.memory = malloc(1);
  
  if(!curl) {
    free(json_payload);
    free(chunk.memory);
    return NULL;
  }
  
  curl_easy_setopt(curl, CURLOPT_URL, "http://127.0.0.1:5000/optimize");
  struct curl_slist *headers = NULL;
  headers = curl_slist_append(headers, "Content-Type: application/json");
  curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
  curl_easy_setopt(curl, CURLOPT_POSTFIELDS, json_payload);
  curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, WriteMemoryCallback);
  curl_easy_setopt(curl, CURLOPT_WRITEDATA, (void *)&chunk);

  TACInstruction *optimized_tac_list = NULL;

  CURLcode res = curl_easy_perform(curl);
  if(res != CURLE_OK) {
    fprintf(stderr, "LLM server request failed: %s\n", curl_easy_strerror(res));
  } else {
    int verification_status = 0;
    char* optimized_tac_str = parse_json_response(chunk.memory, &verification_status);
    
    if (verification_status == -1) {
      fprintf(stderr, "[Notice] LLM optimization FAILED verification. Discarding.\n");
    } else if (optimized_tac_str) {
      const char *opt_filename = "results/optimized_TAC.txt";
      FILE *opt_f = fopen(opt_filename, "w");
      fprintf(opt_f, "%s", optimized_tac_str);
      fclose(opt_f);
      free(optimized_tac_str);
      
      optimized_tac_list = deserialize_tac_from_file(opt_filename);
      if (optimized_tac_list) {
        if (verification_status == 1) {
          printf("Successfully loaded AND verified optimized TAC from server.\n");
        } else {
          printf("Successfully loaded optimized TAC from server (verification unknown).\n");
        }
      } else {
        fprintf(stderr, "Failed to deserialize optimized TAC from server.\n");
      }
    } else {
      fprintf(stderr, "Failed to parse JSON response from server.\n");
    }
  }
  
  curl_slist_free_all(headers);
  curl_easy_cleanup(curl);
  free(json_payload);
  free(chunk.memory);
  
  return optimized_tac_list;
}

// *** NEW FUNCTION ***
char* llm_analyze_error(int line, const char* error, const char* token) {
  // 1. Escape strings
  char* escaped_error = escape_json_string(error);
  char* escaped_token = escape_json_string(token);

  // 2. Prepare JSON payload
  const char *json_template = "{\"line\": %d, \"error\": \"%s\", \"token\": \"%s\"}";
  // Calculate size: template + int (max 10 chars) + error_len + token_len
  size_t payload_size = strlen(json_template) + 10 + strlen(escaped_error) + strlen(escaped_token) + 1;
  char *json_payload = malloc(payload_size);
  sprintf(json_payload, json_template, line, escaped_error, escaped_token);
  
  free(escaped_error);
  free(escaped_token);

  // 3. Send to server with libcurl
  CURL *curl = curl_easy_init();
  struct MemoryStruct chunk = {0};
  chunk.memory = malloc(1); // will be realloc'd
  
  if(!curl) {
    free(json_payload);
    free(chunk.memory);
    return NULL;
  }
  
  curl_easy_setopt(curl, CURLOPT_URL, "http://127.0.0.1:5000/analyze_error");
  struct curl_slist *headers = NULL;
  headers = curl_slist_append(headers, "Content-Type: application/json");
  curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers);
  curl_easy_setopt(curl, CURLOPT_POSTFIELDS, json_payload);
  curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, WriteMemoryCallback);
  curl_easy_setopt(curl, CURLOPT_WRITEDATA, (void *)&chunk);

  char* explanation = NULL;
  CURLcode res = curl_easy_perform(curl);
  if(res != CURLE_OK) {
    fprintf(stderr, "LLM error server request failed: %s\n", curl_easy_strerror(res));
  } else {
    // 4. Parse response
    explanation = parse_error_json_response(chunk.memory);
    if (!explanation) {
      fprintf(stderr, "Failed to parse error explanation from server.\n");
    }
  }
  
  // Cleanup
  curl_slist_free_all(headers);
  curl_easy_cleanup(curl);
  free(json_payload);
  free(chunk.memory);
  
  return explanation; // This is the malloc'd string, or NULL
}