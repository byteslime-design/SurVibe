#include "ui.h"
#include <stdio.h>
#include <string.h>
#include "lvgl.h"

#define C_BG     lv_color_hex(0x141413)
#define C_CARD   lv_color_hex(0x232221)
#define C_CARD2  lv_color_hex(0x2F2D2B)
#define C_TEXT   lv_color_hex(0xFAF9F5)
#define C_DIM    lv_color_hex(0xA19E96)
#define C_ORANGE lv_color_hex(0xD97757)
#define C_GREEN  lv_color_hex(0x7FA06A)
#define C_RED    lv_color_hex(0xC4574F)
#define C_BLUE   lv_color_hex(0x6A9BCC)

static ui_callbacks_t s_cb;
static agent_t s_agents[MAX_AGENTS];
static int s_count;
static char s_open_id[40], s_shown_ask[40];

static lv_obj_t *s_home, *s_detail, *s_settings;
static lv_obj_t *s_list, *s_summary, *s_empty, *s_clock[3], *s_link[3];
static lv_obj_t *d_name, *d_pill, *d_pill_txt, *d_task, *d_box, *d_ask, *d_allow, *d_deny, *d_note;

static const char *state_text(agent_state_t s)
{
    switch (s) {
    case AG_WORKING: return "Working";
    case AG_WAITING: return "Needs you";
    case AG_DONE:    return "Done";
    case AG_ERROR:   return "Stopped";
    default:         return "Idle";
    }
}
static lv_color_t state_color(agent_state_t s)
{
    switch (s) {
    case AG_WORKING: return C_BLUE;
    case AG_WAITING: return C_ORANGE;
    case AG_DONE:    return C_GREEN;
    case AG_ERROR:   return C_RED;
    default:         return C_DIM;
    }
}

/* ---------- small building blocks ---------- */
static lv_obj_t *plain(lv_obj_t *parent)
{
    lv_obj_t *o = lv_obj_create(parent);
    lv_obj_remove_style_all(o);
    lv_obj_remove_flag(o, LV_OBJ_FLAG_SCROLLABLE);
    return o;
}
static lv_obj_t *text(lv_obj_t *parent, const lv_font_t *f, lv_color_t c, const char *t)
{
    lv_obj_t *l = lv_label_create(parent);
    lv_obj_set_style_text_font(l, f, 0);
    lv_obj_set_style_text_color(l, c, 0);
    lv_label_set_text(l, t);
    return l;
}
static lv_obj_t *new_screen(int idx, const char *title, bool back);
static void show(lv_obj_t *scr) { lv_screen_load(scr); }
static void on_home(lv_event_t *e)     { (void)e; s_open_id[0] = 0; show(s_home); }
static void on_settings(lv_event_t *e) { (void)e; show(s_settings); }

static lv_obj_t *icon_button(lv_obj_t *parent, const char *sym, lv_event_cb_t cb)
{
    lv_obj_t *b = lv_button_create(parent);
    lv_obj_set_size(b, 64, 64);
    lv_obj_set_style_radius(b, 32, 0);
    lv_obj_set_style_bg_color(b, C_CARD, 0);
    lv_obj_set_style_shadow_width(b, 0, 0);
    lv_obj_add_event_cb(b, cb, LV_EVENT_CLICKED, NULL);
    lv_obj_center(text(b, &lv_font_montserrat_28, C_TEXT, sym));
    return b;
}

static lv_obj_t *new_screen(int idx, const char *title, bool back)
{
    lv_obj_t *s = lv_obj_create(NULL);
    lv_obj_set_style_bg_color(s, C_BG, 0);
    lv_obj_remove_flag(s, LV_OBJ_FLAG_SCROLLABLE);
    s_clock[idx] = text(s, &lv_font_montserrat_20, C_DIM, "");
    lv_obj_align(s_clock[idx], LV_ALIGN_TOP_LEFT, 28, 18);
    s_link[idx] = text(s, &lv_font_montserrat_20, C_DIM, LV_SYMBOL_WIFI);
    lv_obj_align(s_link[idx], LV_ALIGN_TOP_RIGHT, -28, 18);
    if (back) lv_obj_align(icon_button(s, LV_SYMBOL_LEFT, on_home), LV_ALIGN_TOP_LEFT, 24, 62);
    if (title) lv_obj_align(text(s, &lv_font_montserrat_36, C_TEXT, title), LV_ALIGN_TOP_LEFT, back ? 108 : 28, 72);
    return s;
}

/* ---------- agent page ---------- */
static void refresh_detail(void)
{
    for (int i = 0; i < s_count; i++) {
        const agent_t *a = &s_agents[i];
        if (strcmp(a->id, s_open_id)) continue;
        bool wait = a->state == AG_WAITING;
        lv_label_set_text(d_name, a->name);
        lv_label_set_text(d_pill_txt, state_text(a->state));
        lv_obj_set_style_bg_color(d_pill, state_color(a->state), 0);
        lv_label_set_text(d_task, a->task[0] ? a->task : "No task yet");
        lv_label_set_text(d_ask, a->ask);
        lv_strlcpy(s_shown_ask, a->ask_id, sizeof s_shown_ask);
        lv_obj_set_flag(d_box, LV_OBJ_FLAG_HIDDEN, !wait);
        lv_obj_set_flag(d_allow, LV_OBJ_FLAG_HIDDEN, !wait);
        lv_obj_set_flag(d_deny, LV_OBJ_FLAG_HIDDEN, !wait);
        lv_obj_set_flag(d_note, LV_OBJ_FLAG_HIDDEN, wait);
        return;
    }
}
void ui_open_agent(const char *id)
{
    lv_strlcpy(s_open_id, id, sizeof s_open_id);
    refresh_detail();
    show(s_detail);
}
static void on_answer(lv_event_t *e)
{
    const char *what = lv_event_get_user_data(e);
    if (s_cb.action && s_open_id[0]) s_cb.action(s_open_id, s_shown_ask, what);
    on_home(NULL);
}
static lv_obj_t *answer_button(const char *sym, lv_color_t c, const char *what, lv_align_t al, int x)
{
    lv_obj_t *b = lv_button_create(s_detail);
    lv_obj_set_size(b, 204, 132);
    lv_obj_set_style_radius(b, 32, 0);
    lv_obj_set_style_bg_color(b, c, 0);
    lv_obj_set_style_shadow_width(b, 0, 0);
    lv_obj_align(b, al, x, -36);
    lv_obj_add_event_cb(b, on_answer, LV_EVENT_CLICKED, (void *)what);
    lv_obj_center(text(b, &lv_font_montserrat_36, C_TEXT, sym));
    return b;
}
static void build_detail(void)
{
    s_detail = new_screen(1, NULL, true);
    d_name = text(s_detail, &lv_font_montserrat_28, C_TEXT, "");
    lv_obj_set_size(d_name, 340, 36);
    lv_label_set_long_mode(d_name, LV_LABEL_LONG_MODE_DOTS);
    lv_obj_align(d_name, LV_ALIGN_TOP_LEFT, 108, 76);

    d_pill = plain(s_detail);
    lv_obj_set_size(d_pill, LV_SIZE_CONTENT, 40);
    lv_obj_set_style_radius(d_pill, 20, 0);
    lv_obj_set_style_bg_opa(d_pill, LV_OPA_COVER, 0);
    lv_obj_set_style_pad_hor(d_pill, 18, 0);
    lv_obj_align(d_pill, LV_ALIGN_TOP_LEFT, 28, 154);
    d_pill_txt = text(d_pill, &lv_font_montserrat_20, C_BG, "");
    lv_obj_align(d_pill_txt, LV_ALIGN_LEFT_MID, 0, 0);

    d_task = text(s_detail, &lv_font_montserrat_28, C_TEXT, "");
    lv_obj_set_width(d_task, 424);
    lv_obj_align(d_task, LV_ALIGN_TOP_LEFT, 28, 216);

    d_box = plain(s_detail);
    lv_obj_set_size(d_box, 424, 216);
    lv_obj_set_style_radius(d_box, 28, 0);
    lv_obj_set_style_bg_color(d_box, C_CARD, 0);
    lv_obj_set_style_bg_opa(d_box, LV_OPA_COVER, 0);
    lv_obj_set_style_pad_all(d_box, 24, 0);
    lv_obj_align(d_box, LV_ALIGN_BOTTOM_MID, 0, -192);
    text(d_box, &lv_font_montserrat_20, C_ORANGE, "Wants to run");
    d_ask = text(d_box, &lv_font_montserrat_20, C_TEXT, "");
    lv_obj_set_size(d_ask, 376, 128);
    lv_label_set_long_mode(d_ask, LV_LABEL_LONG_MODE_DOTS);
    lv_obj_align(d_ask, LV_ALIGN_TOP_LEFT, 0, 36);

    d_deny  = answer_button(LV_SYMBOL_CLOSE, C_CARD2, "deny",  LV_ALIGN_BOTTOM_LEFT, 28);
    d_allow = answer_button(LV_SYMBOL_OK, C_ORANGE, "allow", LV_ALIGN_BOTTOM_RIGHT, -28);

    d_note = text(s_detail, &lv_font_montserrat_20, C_DIM, "Nothing to approve right now");
    lv_obj_align(d_note, LV_ALIGN_BOTTOM_MID, 0, -60);
}

/* ---------- agent list ---------- */
static void on_card(lv_event_t *e)
{
    int i = (int)(intptr_t)lv_event_get_user_data(e);
    if (i < s_count) ui_open_agent(s_agents[i].id);
}
static void add_card(int i)
{
    const agent_t *a = &s_agents[i];
    lv_obj_t *c = plain(s_list);
    lv_obj_set_size(c, 424, 124);
    lv_obj_set_style_radius(c, 28, 0);
    lv_obj_set_style_bg_color(c, C_CARD, 0);
    lv_obj_set_style_bg_color(c, C_CARD2, LV_STATE_PRESSED);
    lv_obj_set_style_bg_opa(c, LV_OPA_COVER, 0);
    if (a->state == AG_WAITING) {
        lv_obj_set_style_outline_width(c, 3, 0);
        lv_obj_set_style_outline_color(c, C_ORANGE, 0);
    }
    lv_obj_add_flag(c, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_add_event_cb(c, on_card, LV_EVENT_CLICKED, (void *)(intptr_t)i);

    lv_obj_t *dot = plain(c);
    lv_obj_set_size(dot, 14, 14);
    lv_obj_set_style_radius(dot, 7, 0);
    lv_obj_set_style_bg_color(dot, state_color(a->state), 0);
    lv_obj_set_style_bg_opa(dot, LV_OPA_COVER, 0);
    lv_obj_align(dot, LV_ALIGN_TOP_LEFT, 24, 31);

    lv_obj_t *n = text(c, &lv_font_montserrat_24, C_TEXT, a->name);
    lv_obj_set_size(n, 258, 30);
    lv_label_set_long_mode(n, LV_LABEL_LONG_MODE_DOTS);
    lv_obj_align(n, LV_ALIGN_TOP_LEFT, 52, 24);
    lv_obj_align(text(c, &lv_font_montserrat_16, state_color(a->state), state_text(a->state)), LV_ALIGN_TOP_RIGHT, -24, 29);

    lv_obj_t *t = text(c, &lv_font_montserrat_20, C_DIM, a->state == AG_WAITING ? a->ask : a->task);
    lv_obj_set_size(t, 348, 26);
    lv_label_set_long_mode(t, LV_LABEL_LONG_MODE_DOTS);
    lv_obj_align(t, LV_ALIGN_TOP_LEFT, 52, 70);
}
void ui_set_agents(const agent_t *list, int count)
{
    if (count > MAX_AGENTS) count = MAX_AGENTS;
    if (count == s_count && !memcmp(list, s_agents, sizeof(agent_t) * count)) return;   // nothing changed
    memcpy(s_agents, list, sizeof(agent_t) * count);
    s_count = count;

    int wait = 0, work = 0;
    lv_obj_clean(s_list);
    for (int pass = 0; pass < 2; pass++)                 // agents that need you go on top
        for (int i = 0; i < count; i++)
            if ((s_agents[i].state == AG_WAITING) == (pass == 0)) add_card(i);
    for (int i = 0; i < count; i++) {
        wait += s_agents[i].state == AG_WAITING;
        work += s_agents[i].state == AG_WORKING;
    }
    if (wait) lv_label_set_text_fmt(s_summary, "%d need%s you, %d working", wait, wait == 1 ? "s" : "", work);
    else      lv_label_set_text_fmt(s_summary, "%d working", work);
    lv_obj_set_flag(s_empty, LV_OBJ_FLAG_HIDDEN, count > 0);
    refresh_detail();
}
static void build_home(void)
{
    s_home = new_screen(0, "Agents", false);
    lv_obj_align(icon_button(s_home, LV_SYMBOL_SETTINGS, on_settings), LV_ALIGN_TOP_RIGHT, -24, 62);
    s_summary = text(s_home, &lv_font_montserrat_20, C_DIM, "");
    lv_obj_align(s_summary, LV_ALIGN_TOP_LEFT, 28, 122);
    s_list = lv_obj_create(s_home);
    lv_obj_remove_style_all(s_list);
    lv_obj_set_size(s_list, 480, 632);
    lv_obj_align(s_list, LV_ALIGN_BOTTOM_MID, 0, 0);
    lv_obj_set_flex_flow(s_list, LV_FLEX_FLOW_COLUMN);
    lv_obj_set_style_pad_hor(s_list, 28, 0);
    lv_obj_set_style_pad_ver(s_list, 6, 0);
    lv_obj_set_style_pad_row(s_list, 16, 0);
    lv_obj_set_scroll_dir(s_list, LV_DIR_VER);
    s_empty = text(s_home, &lv_font_montserrat_20, C_DIM, "No agents yet.\nStart the bridge on your computer.");
    lv_obj_set_style_text_align(s_empty, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_center(s_empty);
}

/* ---------- settings ---------- */
static void on_volume(lv_event_t *e)     { if (s_cb.volume) s_cb.volume(lv_slider_get_value(lv_event_get_target_obj(e))); }
static void on_brightness(lv_event_t *e) { if (s_cb.brightness) s_cb.brightness(lv_slider_get_value(lv_event_get_target_obj(e))); }
static void slider_row(int y, const char *name, int min, int val, lv_event_cb_t cb)
{
    lv_obj_t *card = plain(s_settings);
    lv_obj_set_size(card, 424, 150);
    lv_obj_set_style_radius(card, 28, 0);
    lv_obj_set_style_bg_color(card, C_CARD, 0);
    lv_obj_set_style_bg_opa(card, LV_OPA_COVER, 0);
    lv_obj_align(card, LV_ALIGN_TOP_MID, 0, y);
    lv_obj_align(text(card, &lv_font_montserrat_20, C_TEXT, name), LV_ALIGN_TOP_LEFT, 28, 26);
    lv_obj_t *s = lv_slider_create(card);
    lv_obj_set_size(s, 352, 20);
    lv_obj_align(s, LV_ALIGN_BOTTOM_MID, 0, -38);
    lv_slider_set_range(s, min, 100);
    lv_slider_set_value(s, val, LV_ANIM_OFF);
    lv_obj_set_style_bg_color(s, C_CARD2, LV_PART_MAIN);
    lv_obj_set_style_bg_opa(s, LV_OPA_COVER, LV_PART_MAIN);
    lv_obj_set_style_bg_color(s, C_ORANGE, LV_PART_INDICATOR);
    lv_obj_set_style_bg_color(s, C_TEXT, LV_PART_KNOB);
    lv_obj_set_style_pad_all(s, 10, LV_PART_KNOB);
    lv_obj_add_event_cb(s, cb, LV_EVENT_VALUE_CHANGED, NULL);
}
void ui_open_settings(void) { show(s_settings); }

void ui_set_status(bool wifi, bool bridge, const char *clock)
{
    for (int i = 0; i < 3; i++) {
        if (clock) lv_label_set_text(s_clock[i], clock);
        lv_label_set_text(s_link[i], wifi ? LV_SYMBOL_WIFI : LV_SYMBOL_WARNING);
        lv_obj_set_style_text_color(s_link[i], wifi && bridge ? C_TEXT : wifi ? C_ORANGE : C_RED, 0);
        lv_obj_align(s_link[i], LV_ALIGN_TOP_RIGHT, -28, 18);
    }
}

void ui_init(const ui_callbacks_t *cb, int volume, int brightness)
{
    if (cb) s_cb = *cb;
    build_home();
    build_detail();
    s_settings = new_screen(2, "Settings", true);
    slider_row(164, "Volume", 0, volume, on_volume);
    slider_row(330, "Brightness", 10, brightness, on_brightness);
    show(s_home);
}
