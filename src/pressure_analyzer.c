#include "pressure_analyzer.h"
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

// A simple set (implemented as a linked list) to hold the names of live variables
typedef struct LiveSet {
    char *name;
    struct LiveSet *next;
} LiveSet;

// Check if a var is in the set
static bool set_contains(LiveSet *head, const char *name) {
    for (LiveSet *p = head; p; p = p->next) {
        if (strcmp(p->name, name) == 0) return true;
    }
    return false;
}

// Add a var to the set (if it's a temp and not already there)
static LiveSet* set_add(LiveSet *head, const char *name) {
    // *** THIS IS THE FIX ***
    // We no longer ignore user variables. We only ignore labels.
    if (!name || name[0] == 'L' || set_contains(head, name)) return head;
    
    LiveSet *new_node = (LiveSet*)malloc(sizeof(LiveSet));
    new_node->name = strdup(name);
    new_node->next = head;
    return new_node;
}

// Remove a var from the set
static LiveSet* set_remove(LiveSet *head, const char *name) {
    if (!head || !name) return head; // Return head if no name or empty list
    if (strcmp(head->name, name) == 0) {
        LiveSet *temp = head->next;
        free(head->name);
        free(head);
        return temp;
    }
    head->next = set_remove(head->next, name);
    return head;
}

// Count items in the set
static int set_count(LiveSet *head) {
    int count = 0;
    for (LiveSet *p = head; p; p = p->next) count++;
    return count;
}

// Free the set
static void set_free(LiveSet *head) {
    while(head) {
        LiveSet *temp = head;
        head = head->next;
        free(temp->name);
        free(temp);
    }
}

// Liveness analysis (simplified: assumes variables are dead after last use)
int analyze_max_register_pressure(TACInstruction *head) {
    int max_pressure = 0;
    
    // We iterate through each instruction, considering it the "current" point
    for (TACInstruction *current_instr = head; current_instr; current_instr = current_instr->next) {
        LiveSet *live_now = NULL;
        
        // For each point, we scan *future* instructions to see what's live
        for (TACInstruction *scanner = current_instr; scanner; scanner = scanner->next) {
            
            // If a live variable is redefined, it's no longer live *before* this point
            if (scanner->result.type == ADDR_VAR) {
                live_now = set_remove(live_now, scanner->result.content.name);
            }

            // A variable is "live" if it's used as an argument
            if (scanner->arg1.type == ADDR_VAR) {
                live_now = set_add(live_now, scanner->arg1.content.name);
            }
            if (scanner->arg2.type == ADDR_VAR) {
                live_now = set_add(live_now, scanner->arg2.content.name);
            }
        }
        
        int current_pressure = set_count(live_now);
        if (current_pressure > max_pressure) {
            max_pressure = current_pressure;
        }
        
        set_free(live_now);
    }

    return max_pressure;
}



