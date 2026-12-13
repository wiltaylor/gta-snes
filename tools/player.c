// Small, headless LakeSnes adapter. The browser and the integration tests
// use exactly this ABI. No files, clocks, or emulated game logic live here.
#include "snes.h"
#include <stdint.h>

#define API(name) __attribute__((export_name(#name)))

static Snes *console;
static uint8_t image[4 * 1024 * 1024];
static uint32_t pixels[256 * 224];
static int16_t samples[2 * 800];

// Omit the upstream frontend's console logging and WASI stdio imports.
int quiet_printf(const char *format, ...) { return 0; }

API(rom) uint8_t *rom(void) { return image; }

API(load) int load(void) {
    if (console)
        snes_free(console);
    console = snes_init();
    return snes_loadRom(console, image, sizeof image);
}

API(sram) uint8_t *sram(void) { return console->cart->ram; }
API(wram) uint8_t *wram(void) { return console->ram; }
API(reset) void reset(void) { snes_reset(console, true); }

// Bits 0..11 are B, Y, Select, Start, Up, Down, Left, Right, A, X, L, R.
API(frame) int16_t *frame(int pad) {
    console->input1->currentState = pad;
    snes_runFrame(console);
    snes_setSamples(console, samples, 800);
    return samples;
}

API(video) uint32_t *video(void) {
    // The cartridge uses 256x224 non-interlaced video. Read one of each
    // pair of doubled pixels from the latest field and swizzle BGRA to RGBA.
    Ppu *ppu = console->ppu;
    const uint8_t *p = ppu->pixelBuffer + (ppu->evenFrame ? 0 : 239 * 2048);
    for (int i = 0; i < 256 * 224; ++i, p += 8)
        pixels[i] = 0xff000000u | (p[0] << 16) | (p[1] << 8) | p[2];
    return pixels;
}
