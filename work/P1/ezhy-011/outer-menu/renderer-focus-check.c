
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "SharkyBootMenu.h"
static SHARKY_FB mHuanmengFb;
static SHARKY_MENU_LAYOUT mHuanmengLayout;
static uint32_t min_u32(uint32_t a, uint32_t b) { return a < b ? a : b; }
#define HUANMENG_FOCUS_EDGE 96
static SHARKY_RECT mHuanmengFocusRect;
static uint32_t mHuanmengUnderFocus[HUANMENG_FOCUS_EDGE * HUANMENG_FOCUS_EDGE];

bool kshim_lvgl_huanmeng_active(void)
{
  return mHuanmengFb.Pixels != NULL;
}

static void HuanmengPaintFocus(uint32_t Focus)
{
  const SHARKY_FB *Fb = &mHuanmengFb;
  const size_t Stride = Fb->Stride;
  SHARKY_RECT Dirty = mHuanmengFocusRect;
  for (int32_t Row = 0; Row < Dirty.H; ++Row)
    memcpy(Fb->Pixels + (size_t)(Dirty.Y + Row) * Stride + Dirty.X,
           mHuanmengUnderFocus + Row * HUANMENG_FOCUS_EDGE, (size_t)Dirty.W * sizeof(uint32_t));

  const SHARKY_MENU_LAYOUT *Layout = &mHuanmengLayout;
  const SHARKY_RECT *Card = &Layout->CardRect[Focus];
  bool Primary = Layout->Spec.Items[Focus].Role == SharkyRolePrimary;
  int32_t Diameter = SharkyScaleI32(58, Layout->ScaleNum, Layout->ScaleDen);
  Diameter = min_u32(HUANMENG_FOCUS_EDGE - 8, min_u32(Diameter, Card->H / 2));
  int32_t X = Card->X + Card->W - SharkyScaleI32(108, Layout->ScaleNum, Layout->ScaleDen);
  int32_t Y = Card->Y + Card->H / 2;
  if (Primary) {
    int32_t Span = Diameter + 8;
    Dirty = (SHARKY_RECT){ X - Span / 2, Y - Span / 2, Span, Span };
  } else {
    Dirty = (SHARKY_RECT){ Card->X + Card->W / 2 - 28, Card->Y + Card->H - 14, 56, 4 };
  }

  mHuanmengFocusRect = (SHARKY_RECT){0};
  if (Dirty.X < 0 || Dirty.Y < 0 || Dirty.X + Dirty.W > (int32_t)Fb->Width ||
      Dirty.Y + Dirty.H > (int32_t)Fb->Height)
    return;

  for (int32_t Row = 0; Row < Dirty.H; ++Row)
    memcpy(mHuanmengUnderFocus + Row * HUANMENG_FOCUS_EDGE,
           Fb->Pixels + (size_t)(Dirty.Y + Row) * Stride + Dirty.X,
           (size_t)Dirty.W * sizeof(uint32_t));
  mHuanmengFocusRect = Dirty;
  if (Primary)
    SharkyDrawRadioIndicator(Fb, X, Y, Diameter, 1u);
  else
    SharkyFillRectAlpha(Fb, Dirty.X, Dirty.Y, Dirty.W, Dirty.H, SHARKY_COL_CARD_SEL_BD, 255u);
}


int main(void)
{
    const size_t w = 3048, h = 2032, stride = 3072;
    const size_t bytes = stride * h * sizeof(uint32_t);
    uint32_t *frame = calloc(1, bytes);
    uint32_t *base = malloc(bytes);
    assert(frame && base);
    SHARKY_MENU_SPEC spec = {
        .Title = "启动菜单",
        .ItemCount = 3,
        .Items = {
            {.Label = "澎湃 OS 4", .Icon = SharkyIconHyperOs},
            {.Label = "macOS V4"},
            {.Label = "设置", .Role = SharkyRoleUtility},
        }
    };
    for (int format = SharkyPixelBgrx; format <= SharkyPixelRgbx; ++format) {
        mHuanmengFocusRect = (SHARKY_RECT){0};
        mHuanmengFb = (SHARKY_FB){frame, w, h, stride, format};
        SharkyMenuRenderRich(&mHuanmengFb, &spec, UINT32_MAX, 0, 0, "",
                            SHARKY_COL_STATUS_TX, &mHuanmengLayout);
        memcpy(base, frame, bytes);
        for (int j = 0; j < 6; ++j) {
            HuanmengPaintFocus(j % 3);
            SHARKY_RECT r = mHuanmengFocusRect;
            assert(r.W > 0 && r.H > 0);
            size_t changed = 0;
            for (size_t i = 0; i < stride * h; ++i) {
                if (frame[i] != base[i]) {
                    const int x = i % stride, y = i / stride;
                    assert(x >= r.X && x < r.X + r.W);
                    assert(y >= r.Y && y < r.Y + r.H);
                    ++changed;
                }
            }
            assert(changed && changed <= 96 * 96);
        }
    }
    free(base);
    free(frame);
    puts("PASS: actual focus updater only changes marker pixels at 3048x2032 in both pixel orders, across repeated focus changes");
}
