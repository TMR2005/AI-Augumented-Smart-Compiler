// llm_helper.c
#include "llm_helper.h"
#include "tac_serializer.h" // We need our serializer/deserializer
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <curl/curl.h>
#include <errno.h>
#include <sys/wait.h>
#include <unistd.h>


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



#ifndef MINIC_ROOT
#define MINIC_ROOT "."
#endif

// Exchange only TAC through private files. The Python worker owns HTTP, usage
// accounting and verification. Never pass a key via argv or a shell command.
TACInstruction *llm_optimize_tac(TACInstruction *head, const char *provider, int budget) {
  char dir[] = "/tmp/minic-XXXXXX";
  char source[64], proposal[64], count[16];
  snprintf(count, sizeof(count), "%d", budget);
  TACInstruction *result = NULL;
  if (!mkdtemp(dir)) return NULL;
  snprintf(source, sizeof(source), "%s/in.tac", dir);
  snprintf(proposal, sizeof(proposal), "%s/out.tac", dir);
  if (serialize_tac_to_file(head, source)) goto done;
  fflush(stdout);
  pid_t child = fork();
  if (!child) {
    execlp("python3", "python3", "-B", MINIC_ROOT "/llm/compiler_bridge.py",
           source, proposal, provider, count, (char *)NULL);
    _exit(127);
  }
  if (child > 0) {
    int status;
    pid_t completed;
    do {
      completed = waitpid(child, &status, 0);
    } while (completed < 0 && errno == EINTR);
    if (completed == child && WIFEXITED(status) && WEXITSTATUS(status) == 0)
      result = deserialize_tac_from_file(proposal);
  }
done:
  unlink(proposal);
  unlink(source);
  rmdir(dir);
  return result;
}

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
  chunk.memory = calloc(1, 1); // will be realloc'd
  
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