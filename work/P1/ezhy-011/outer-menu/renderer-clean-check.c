#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "SharkyBootMenu.h"

static uint64_t frame_sum(const uint32_t *pixels, size_t count)
{
    uint64_t sum = 0;
    for (size_t i = 0; i < count; ++i)
        sum += pixels[i];
    return sum;
}

int main(void)
{
    const uint32_t width = 3048, height = 2032, stride = 3072;
    const size_t words = (size_t)stride * height;
    uint32_t *pixels = calloc(words, sizeof(*pixels));
    assert(pixels != NULL);
    SHARKY_MENU_SPEC spec = {

        .Title = "启动菜单",
        .FooterHint = "音量键：切换    电源键：确认",
        .ItemCount = 7,
        .Items = {
            {.Label = "澎湃 OS 4", .Icon = SharkyIconHyperOs},
            {.Label = "macOS V4", .AccentHex = 0x84D4FFu},
            {.Label = "启动模式", .Role = SharkyRoleUtility},
            {.Label = "设置", .Role = SharkyRoleUtility},
            {.Label = "Device info", .Role = SharkyRoleUtility},
            {.Label = "重新启动", .Role = SharkyRoleUtility},
            {.Label = "关机", .Role = SharkyRoleUtility},
        }
    };
    for (int format = SharkyPixelBgrx; format <= SharkyPixelRgbx; ++format) {
        SHARKY_FB fb = {pixels, width, height, stride, format};
        SHARKY_MENU_LAYOUT layout;
        SharkyMenuRenderRich(&fb, &spec, 0, 0, 1000, "正在启动", SHARKY_COL_STATUS_TX, &layout);
        assert(layout.PrimaryCount == 2 && layout.UtilityCount == 5);
        assert((pixels[0] >> 24) == 255);
        uint32_t x = (uint32_t)layout.AvatarRect.X + (uint32_t)layout.AvatarRect.W / 2;
        uint32_t y = (uint32_t)layout.AvatarRect.Y + (uint32_t)layout.AvatarRect.H / 2;
        uint32_t top_left = pixels[(size_t)y * stride + x];
        SharkyFillBgRect(&fb, x, y, 1, 1);
        assert(top_left == pixels[(size_t)y * stride + x]);
        uint64_t first = frame_sum(pixels, words);
        SharkyMenuUpdateCountdown(&fb, &layout, 400, "2 s", SHARKY_COL_STATUS_TX, NULL);
        uint64_t countdown = frame_sum(pixels, words);
        assert(first != countdown);
        SharkyMenuRenderInteractive(&fb, &layout, 1, 0, 0, "", SHARKY_COL_STATUS_TX, NULL);
        assert(countdown != frame_sum(pixels, words));
        for (uint32_t y = 0; y < height; ++y)
            for (uint32_t x = width; x < stride; ++x)
                assert(pixels[(size_t)y * stride + x] == 0);
    }
    free(pixels);
    puts("PASS: 3048x2032, two pixel orders, OS focus, countdown, stride padding");
    return 0;
}

