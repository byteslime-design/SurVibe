#pragma once
// Wi-Fi plus a small loop that asks the bridge for the agent list every 2 seconds.
void net_start(void);
void net_send_action(const char *agent_id, const char *ask_id, const char *what);   // safe to call from the screen code
