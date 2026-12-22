// Runs the real SurVibe screens on a PC and saves them as pictures.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lvgl.h"
#include "../main/ui.h"
#define W 480
#define H 800
static uint8_t buf[W * H * 3];
static void flush(lv_display_t *d, const lv_area_t *a, uint8_t *p) { (void)a; (void)p; lv_display_flush_ready(d); }
static void save(const char *name)
{
    lv_obj_invalidate(lv_screen_active()); lv_refr_now(NULL);
    FILE *f = fopen(name, "wb"); fprintf(f, "P6 %d %d 255\n", W, H);
    for (int i = 0; i < W * H; i++) { fputc(buf[i*3+2], f); fputc(buf[i*3+1], f); fputc(buf[i*3], f); }
    fclose(f); printf("saved %s\n", name);
}
static char last[64];
static void act(const char *id, const char *ask, const char *what) { snprintf(last, sizeof last, "%s:%s:%s", id, ask, what); }
static void vol(int v) { printf("volume %d\n", v); }
/* finds the first clickable object whose label shows this symbol and taps it */
static int tap(lv_obj_t *o, const char *sym)
{
    for (uint32_t i = 0; i < lv_obj_get_child_count(o); i++) {
        lv_obj_t *c = lv_obj_get_child(o, i);
        if (lv_obj_check_type(c, &lv_label_class) && !strcmp(lv_label_get_text(c), sym)) { lv_obj_send_event(o, LV_EVENT_CLICKED, NULL); return 1; }
        if (tap(c, sym)) return 1;
    }
    return 0;
}
int main(void)
{
    lv_init();
    lv_display_t *d = lv_display_create(W, H);
    lv_display_set_color_format(d, LV_COLOR_FORMAT_RGB888);
    lv_display_set_buffers(d, buf, NULL, sizeof buf, LV_DISPLAY_RENDER_MODE_FULL);
    lv_display_set_flush_cb(d, flush);
    ui_callbacks_t cb = { .action = act, .volume = vol };
    ui_init(&cb, 60, 80);
    ui_set_status(true, false, "11:42");
    save("0_empty.ppm");
    static agent_t a[4];
    a[0] = (agent_t){ .id="1", .name="Website", .task="Fixing the login page", .state=AG_WORKING };
    a[1] = (agent_t){ .id="2", .name="Homework helper", .task="Making flash cards for the history test", .ask="git push origin main", .ask_id="q7", .state=AG_WAITING };
    a[2] = (agent_t){ .id="3", .name="Game mod", .task="All 24 tests passed", .state=AG_DONE };
    a[3] = (agent_t){ .id="4", .name="Research", .task="Reading about bees", .state=AG_WORKING };
    ui_set_status(true, true, "11:42"); ui_set_agents(a, 4);
    save("1_agents.ppm");
    ui_open_agent("2"); save("2_approve.ppm");
    if (!tap(lv_screen_active(), LV_SYMBOL_OK) || strcmp(last, "2:q7:allow")) { puts("FAIL allow"); return 1; }
    ui_open_agent("2");
    if (!tap(lv_screen_active(), LV_SYMBOL_CLOSE) || strcmp(last, "2:q7:deny")) { puts("FAIL deny"); return 1; }
    ui_open_agent("1"); save("3_working.ppm");
    ui_open_settings(); save("4_settings.ppm");
    for (int k = 0; k < 300; k++) { a[k % 4].state = (agent_state_t)(k % 5); ui_set_agents(a, k % 5); lv_timer_handler(); }   // churn
    puts("all good"); return 0;
}
