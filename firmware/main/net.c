#include "net.h"
#include <string.h>
#include "cJSON.h"
#include "bsp/esp-bsp.h"
#include "esp_event.h"
#include "esp_http_client.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "sdkconfig.h"
#include "ui.h"

static const char *TAG = "net";
static volatile bool s_online;
typedef struct { char id[40]; char ask_id[40]; char what[8]; } action_t;
static QueueHandle_t s_actions;

static void on_event(void *arg, esp_event_base_t base, int32_t id, void *data)
{
    (void)arg; (void)data;
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_START) esp_wifi_connect();
    if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) { s_online = false; esp_wifi_connect(); }
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) { s_online = true; ESP_LOGI(TAG, "online"); }
}

typedef struct { char *buf; int len, cap; } body_t;
static esp_err_t on_http(esp_http_client_event_t *e)
{
    body_t *b = e->user_data;
    if (e->event_id == HTTP_EVENT_ON_DATA && b && b->len + e->data_len < b->cap) {
        memcpy(b->buf + b->len, e->data, e->data_len);
        b->len += e->data_len;
        b->buf[b->len] = 0;
    }
    return ESP_OK;
}
/* returns the HTTP status, or -1 when the bridge can't be reached */
static int request(const char *path, const char *post, body_t *out)
{
    char url[160];
    snprintf(url, sizeof url, "%s%s", CONFIG_SURVIBE_BRIDGE_URL, path);
    esp_http_client_config_t cfg = { .url = url, .timeout_ms = 4000, .event_handler = on_http, .user_data = out };
    esp_http_client_handle_t c = esp_http_client_init(&cfg);
    if (!c) return -1;
    esp_http_client_set_header(c, "X-SurVibe-Token", CONFIG_SURVIBE_BRIDGE_TOKEN);
    if (post) {
        esp_http_client_set_method(c, HTTP_METHOD_POST);
        esp_http_client_set_header(c, "Content-Type", "application/json");
        esp_http_client_set_post_field(c, post, strlen(post));
    }
    int status = esp_http_client_perform(c) == ESP_OK ? esp_http_client_get_status_code(c) : -1;
    esp_http_client_cleanup(c);
    return status;
}

static void copy_str(char *dst, size_t n, const cJSON *obj, const char *key)
{
    const cJSON *v = cJSON_GetObjectItemCaseSensitive(obj, key);
    strlcpy(dst, cJSON_IsString(v) ? v->valuestring : "", n);
}
static agent_state_t to_state(const char *s)
{
    if (!strcmp(s, "working")) return AG_WORKING;
    if (!strcmp(s, "waiting")) return AG_WAITING;
    if (!strcmp(s, "done"))    return AG_DONE;
    if (!strcmp(s, "error"))   return AG_ERROR;
    return AG_IDLE;
}

static void net_task(void *arg)
{
    (void)arg;
    static char buf[8192];
    static agent_t list[MAX_AGENTS];
    for (;;) {
        action_t a;
        while (s_online && xQueueReceive(s_actions, &a, 0) == pdTRUE) {
            cJSON *j = cJSON_CreateObject();
            cJSON_AddStringToObject(j, "id", a.id);
            cJSON_AddStringToObject(j, "ask_id", a.ask_id);
            cJSON_AddStringToObject(j, "action", a.what);
            char *txt = cJSON_PrintUnformatted(j);
            int st = txt ? request("/action", txt, NULL) : -1;
            ESP_LOGI(TAG, "%s -> %s (%d)", a.id, a.what, st);
            cJSON_free(txt);
            cJSON_Delete(j);
        }
        body_t body = { .buf = buf, .cap = sizeof buf };
        buf[0] = 0;
        bool ok = s_online && request("/agents", NULL, &body) == 200;
        cJSON *root = ok ? cJSON_Parse(buf) : NULL;
        char clock[8] = "";
        int n = 0;
        if (root) {
            copy_str(clock, sizeof clock, root, "clock");
            memset(list, 0, sizeof list);
            const cJSON *it;
            cJSON_ArrayForEach(it, cJSON_GetObjectItemCaseSensitive(root, "agents")) {
                if (n == MAX_AGENTS) break;
                char st[12];
                copy_str(list[n].id, sizeof list[n].id, it, "id");
                copy_str(list[n].name, sizeof list[n].name, it, "name");
                copy_str(list[n].task, sizeof list[n].task, it, "task");
                copy_str(list[n].ask, sizeof list[n].ask, it, "ask");
                copy_str(list[n].ask_id, sizeof list[n].ask_id, it, "ask_id");
                copy_str(st, sizeof st, it, "state");
                list[n].state = to_state(st);
                n++;
            }
        }
        if (bsp_display_lock(1000) == ESP_OK) {
            if (root) ui_set_agents(list, n);
            ui_set_status(s_online, root != NULL, clock[0] ? clock : NULL);
            bsp_display_unlock();
        }
        cJSON_Delete(root);
        action_t peek;                                   // wakes up at once when you tap a button
        xQueuePeek(s_actions, &peek, pdMS_TO_TICKS(2000));
        if (!s_online) vTaskDelay(pdMS_TO_TICKS(500));
    }
}

void net_send_action(const char *id, const char *ask_id, const char *what)
{
    action_t a;
    strlcpy(a.id, id, sizeof a.id);
    strlcpy(a.ask_id, ask_id, sizeof a.ask_id);
    strlcpy(a.what, what, sizeof a.what);
    xQueueSend(s_actions, &a, 0);
}

void net_start(void)
{
    s_actions = xQueueCreate(8, sizeof(action_t));
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    esp_netif_create_default_wifi_sta();
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&init));
    ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_event, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_event, NULL));
    wifi_config_t w = { 0 };
    strlcpy((char *)w.sta.ssid, CONFIG_SURVIBE_WIFI_SSID, sizeof w.sta.ssid);
    strlcpy((char *)w.sta.password, CONFIG_SURVIBE_WIFI_PASS, sizeof w.sta.password);
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &w));
    ESP_ERROR_CHECK(esp_wifi_start());
    xTaskCreate(net_task, "net", 8192, NULL, 4, NULL);
}
