// ATtiny402, 10 MHz. PA3 audio, PA7 LED PWM, PA6 supply sense, PA2 calibrate (short to GND).
#define F_CPU 10000000UL
#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/eeprom.h>
#include <avr/sleep.h>
#include <avr/wdt.h>
#include <util/atomic.h>
#include "dsp.h"

#define CAL_DB 80                // play this level at the board when calibrating
#define MAGIC 0xA5
#define VP(v) ((uint16_t)((v) * 1024 / 3.3 * 22 / 122))

typedef struct { uint8_t magic; config_t c; } stored_t;
static stored_t EEMEM ee;
static config_t cfg = { NOMINAL_LG94, 50, 50, 200 };

static volatile uint32_t block_energy;
static volatile uint8_t block_ready;
static volatile uint16_t led, supply;

ISR(TCB0_INT_vect) {
    static uint8_t n, slow, dither;
    static uint16_t last = 512;
    TCB0.INTFLAGS = TCB_CAPT_bm;
    uint16_t r = ADC0.RES;
    // One sample in every 2048 reads the supply instead; audio repeats its last value.
    if (ADC0.MUXPOS == ADC_MUXPOS_AIN6_gc) { supply = r; r = last; ADC0.MUXPOS = ADC_MUXPOS_AIN3_gc; }
    else if (n == 0 && ++slow == 64) { slow = 0; ADC0.MUXPOS = ADC_MUXPOS_AIN6_gc; }
    ADC0.COMMAND = ADC_STCONV_bm;
    last = r;
    dsp_sample(r);
    // Dither the 8-bit PWM so faint levels fade smoothly.
    uint8_t lo = (uint8_t)led, hi = (uint8_t)(led >> 8), d = dither;
    dither += lo;
    if (dither < d && hi != 255) hi++;
    TCA0.SINGLE.CMP0BUF = hi;
    if (++n == BLOCK) { n = 0; block_energy = energy; energy = 0; block_ready = 1; }
}

static uint32_t next_block(void) {
    uint32_t e;
    while (!block_ready) sleep_mode();
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { block_ready = 0; e = block_energy; }
    wdt_reset();
    return e;
}
static void set_led(uint16_t v) { ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { led = v; } }
static void wait_blocks(uint16_t n) { while (n--) next_block(); }

static void calibrate(void) {
    set_led(0);
    wait_blocks(300);
    int32_t sum = 0;
    for (uint16_t i = 0; i < 1024; i++) sum += lg2_x256(next_block());
    int16_t lg94 = (int16_t)(sum / 1024) + (94 - CAL_DB) * LG_PER_DB_X256;
    int16_t off = lg94 - NOMINAL_LG94;
    uint8_t ok = off > -10 * LG_PER_DB_X256 && off < 10 * LG_PER_DB_X256;
    if (ok) {
        cfg.lg94 = lg94;
        stored_t s = { MAGIC, cfg };
        eeprom_update_block(&s, &ee, sizeof s);
    }
    // Two slow blinks: saved. Eight fast ones: level was too far off, nothing changed.
    for (uint8_t i = ok ? 2 : 8; i; i--) { set_led(20000); wait_blocks(ok ? 300 : 60); set_led(0); wait_blocks(ok ? 300 : 60); }
    while (!(PORTA.IN & PIN2_bm)) next_block();
}

int main(void) {
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB, CLKCTRL_PDIV_2X_gc | CLKCTRL_PEN_bm);
    wdt_enable(WDTO_250MS);
    PORTA.DIRSET = PIN7_bm;
    PORTA.PIN1CTRL = PORT_PULLUPEN_bm;
    PORTA.PIN2CTRL = PORT_PULLUPEN_bm;
    PORTA.PIN3CTRL = PORTA.PIN6CTRL = PORT_ISC_INPUT_DISABLE_gc;

    stored_t s;
    eeprom_read_block(&s, &ee, sizeof s);
    if (s.magic == MAGIC && s.c.range_db) cfg = s.c;

    PORTMUX.CTRLC = PORTMUX_TCA00_ALTERNATE_gc;
    TCA0.SINGLE.PER = 254;       // a compare value of 255 is then fully on
    TCA0.SINGLE.CTRLB = TCA_SINGLE_CMP0EN_bm | TCA_SINGLE_WGMODE_SINGLESLOPE_gc;
    TCA0.SINGLE.CTRLA = TCA_SINGLE_ENABLE_bm;

    ADC0.CTRLB = ADC_SAMPNUM_ACC1_gc;
    ADC0.CTRLC = ADC_SAMPCAP_bm | ADC_REFSEL_VDDREF_gc | ADC_PRESC_DIV8_gc;
    ADC0.MUXPOS = ADC_MUXPOS_AIN3_gc;
    ADC0.CTRLA = ADC_ENABLE_bm;

    // Two PWM periods per sample, so PWM ripple lands at a constant offset.
    TCB0.CCMP = 509;
    TCB0.INTCTRL = TCB_CAPT_bm;
    TCB0.CTRLA = TCB_ENABLE_bm;
    set_sleep_mode(SLEEP_MODE_IDLE);
    sei();

    wait_blocks(900);            // stay dark while the bus and the amplifier settle
    uint16_t limit = 65535, hold = 0;
    uint8_t held = 0;
    for (;;) {
        uint16_t v = dsp_block(next_block(), &cfg), sup;
        // Shed load if the bus sags, and wait about 2 s before trying again.
        ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { sup = supply; }
        if (sup < VP(6.0)) { limit = 0; hold = 1200; }
        else if (sup < VP(7.0) && limit) { limit = 16384; hold = 1200; }
        else if (hold && !--hold) limit = 65535;
        set_led(v < limit ? v : limit);
        if (PORTA.IN & PIN2_bm) held = 0;
        else if (++held == 60) { calibrate(); held = 0; }
    }
}
