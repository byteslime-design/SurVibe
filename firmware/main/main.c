/* SurVibe firmware for the Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C
 *
 * STATUS: not run on the real board yet. The screens (ui.c) compile and run on a PC, see ../sim.
 *
 * Build:  install ESP-IDF 5.5.5 or a later 5.5, then in this firmware folder:
 *           idf.py set-target esp32p4
 *           idf.py menuconfig        -> "SurVibe": Wi-Fi name, password, bridge address, token
 *           idf.py -p COM5 flash monitor     (use your own port; plug into "USB TO UART")
 */
#include "bsp/display.h"
#include "bsp/esp-bsp.h"
#include "esp_log.h"
#include "net.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "ui.h"

static esp_codec_dev_handle_t s_speaker;
static nvs_handle_t s_nvs;

static void set_volume(int v)
{
    if (s_speaker) esp_codec_dev_set_out_vol(s_speaker, v);
    nvs_set_i32(s_nvs, "volume", v);
    nvs_commit(s_nvs);
}
static void set_brightness(int v)
{
    bsp_display_brightness_set(v);
    nvs_set_i32(s_nvs, "bright", v);
    nvs_commit(s_nvs);
}

void app_main(void)
{
    esp_err_t e = nvs_flash_init();
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        e = nvs_flash_init();
    }
    ESP_ERROR_CHECK(e);
    ESP_ERROR_CHECK(nvs_open("survibe", NVS_READWRITE, &s_nvs));
    int32_t volume = 60, bright = 80;
    nvs_get_i32(s_nvs, "volume", &volume);
    nvs_get_i32(s_nvs, "bright", &bright);

    bsp_display_cfg_t cfg = {
        .lv_adapter_cfg = ESP_LV_ADAPTER_DEFAULT_CONFIG(),
        .rotation = ESP_LV_ADAPTER_ROTATE_0,
        .tear_avoid_mode = ESP_LV_ADAPTER_TEAR_AVOID_MODE_TRIPLE_PARTIAL,
        .touch_flags = { 0 },
    };
    bsp_display_start_with_config(&cfg);
    s_speaker = bsp_audio_codec_speaker_init();
    if (s_speaker) esp_codec_dev_set_out_vol(s_speaker, volume);

    static const ui_callbacks_t cb = { .action = net_send_action, .volume = set_volume, .brightness = set_brightness };
    bsp_display_lock(-1);
    ui_init(&cb, volume, bright);
    bsp_display_unlock();
    bsp_display_brightness_set(bright);

    net_start();
}
