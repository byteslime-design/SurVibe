// SurVibe screens. Pure LVGL, no board code, so the same file runs in ../sim on a PC.
#pragma once
#include <stdbool.h>

#define MAX_AGENTS 12

typedef enum { AG_IDLE, AG_WORKING, AG_WAITING, AG_DONE, AG_ERROR } agent_state_t;

typedef struct {
    char id[40];
    char name[32];
    char task[128];
    char ask[200];          // what it wants permission for (only when AG_WAITING)
    char ask_id[40];        // goes back with the answer, so you only ever approve what was on screen
    agent_state_t state;
} agent_t;

typedef struct {
    void (*action)(const char *agent_id, const char *ask_id, const char *what);   // "allow", "deny"
    void (*volume)(int percent);
    void (*brightness)(int percent);
} ui_callbacks_t;

void ui_init(const ui_callbacks_t *cb, int volume, int brightness);
void ui_set_agents(const agent_t *list, int count);           // call with the display lock held
void ui_set_status(bool wifi, bool bridge, const char *clock);
void ui_open_agent(const char *agent_id);
void ui_open_settings(void);
