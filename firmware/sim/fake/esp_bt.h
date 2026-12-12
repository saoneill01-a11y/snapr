#pragma once
// fake ESP32 Bluetooth power control for the Mac simulator (the bench sets +9 dBm; nothing to do here)
enum esp_ble_power_type_t { ESP_BLE_PWR_TYPE_DEFAULT, ESP_BLE_PWR_TYPE_ADV, ESP_BLE_PWR_TYPE_SCAN };
enum esp_power_level_t { ESP_PWR_LVL_N12, ESP_PWR_LVL_N9, ESP_PWR_LVL_N6, ESP_PWR_LVL_N3, ESP_PWR_LVL_N0,
                         ESP_PWR_LVL_P3, ESP_PWR_LVL_P6, ESP_PWR_LVL_P9 };
inline int esp_ble_tx_power_set(esp_ble_power_type_t, esp_power_level_t) { return 0; }
