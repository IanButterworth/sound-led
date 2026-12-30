// Sound level to LED brightness. No hardware access, so the host test runs the same code as the chip.
#pragma once
#include <stdint.h>

#define BLOCK 32                 // samples per level update, 1.64 ms at 19531 samples/s
#define LG_PER_DB_X256 85        // 256 * log2(10) / 10
#define NOMINAL_LG94 6923        // 256 * log2(block energy) for a nominal mic at 94 dB SPL

typedef struct {
    int16_t lg94;                // block energy at 94 dB for this board, 256 * log2
    uint8_t floor_db, range_db;  // dark at floor, full brightness at floor + range
    uint16_t decay_db_s;         // fade speed
    int8_t trim;                 // sensitivity, half dB; higher lights up sooner
    uint8_t max;                 // brightness limit
} config_t;

#define DC_MID ((int32_t)8192 << 16)
static int32_t dc = DC_MID;     // DC level, 1/16 ADC step in the top half
static uint32_t energy;
static uint16_t env;             // held level above the floor, dB * 256
static uint8_t level;            // latest sound level, half dB, without trim

// Removes the DC level with a 97 Hz high-pass, then accumulates energy. This runs 19531
// times a second and must leave time for the data link, so it avoids long shifts.
static inline void dsp_sample(uint16_t adc) {
    int16_t y = (int16_t)((adc << 4) - (uint16_t)((uint32_t)dc >> 16));
    dc += ((int32_t)y * 8) << 8;
    energy += (uint32_t)((int32_t)y * y);
}

static int16_t lg2_x256(uint32_t v) {
    if (!v) return 0;
    uint8_t n = 31;
    while (!(v & 0x80000000UL)) { v <<= 1; n--; }
    uint8_t f = (uint8_t)(v >> 23);
    // log2(1 + f) is close to f + 0.344 f (1 - f)
    uint16_t bow = (uint16_t)(((uint32_t)f * (uint16_t)(256 - f) * 88) >> 16);
    return (int16_t)(((int16_t)n << 8) + f + bow);
}

// Returns LED drive, 0 to 65535, from one block of energy.
static uint16_t dsp_block(uint32_t e, const config_t *c) {
    int32_t db = ((int32_t)(lg2_x256(e) - c->lg94) * 256) / LG_PER_DB_X256 + (94L << 8);
    level = db < 0 ? 0 : db > 127L << 8 ? 254 : (uint8_t)(db >> 7);
    db += ((int32_t)c->trim * 128) - ((int32_t)c->floor_db << 8);
    uint16_t top = (uint16_t)c->range_db << 8;
    if (db < 0) db = 0;
    if (db > top) db = top;
    uint16_t step = (uint16_t)(((uint32_t)c->decay_db_s * 256 * BLOCK) / 19531);
    env = env > step ? env - step : 0;
    if ((uint16_t)db > env) env = (uint16_t)db;
    // Squaring makes equal dB steps look roughly like equal brightness steps.
    uint32_t u = ((uint32_t)env << 8) / c->range_db;   // 0 to 65536
    if (u > 65535) u = 65535;
    return (uint16_t)((((u * u) >> 16) * (c->max + 1UL)) >> 8);
}
