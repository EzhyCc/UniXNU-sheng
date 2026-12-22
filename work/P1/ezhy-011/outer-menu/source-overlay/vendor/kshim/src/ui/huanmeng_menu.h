/* Adaptation of the MIT Sharky renderer, upstream c4ff4a31177b.
 * LVGL owns focus and input. This file only paints the main page. */
static SHARKY_MENU_LAYOUT mHuanmengLayout;
static uint32_t mHuanmengDefault;
static uint32_t mHuanmengFocus;
static uint32_t mHuanmengProgress;
static char mHuanmengStatus[64];
static bool mHuanmengDrawn;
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

static bool HuanmengHasSmallGlyphs(const char *Text)
{
  sharky_u32 Position = 0;
  while (Text[Position] != '\0') {
    if (SharkyFindGlyph(&gSharkyFontSm, SharkyNextUtf8(Text, &Position)) == NULL)
      return false;
  }
  return true;
}

void kshim_lvgl_huanmeng_start(kshim_lvgl_t *Context, bool HasDefault)
{
  if (!kshim_lvgl_ready(Context) || mFramebuffer->bpp != 32U ||
      mFramebuffer->stride % 4U != 0U || mFramebuffer->render_address % 4U != 0U ||
      Context->Rotation != KSHIM_FB_ROTATION_0 ||
      Context->EntryCount > SHARKY_MENU_MAX_ITEMS)
    return;

  SHARKY_PIXEL_FORMAT Format;
  switch (mFramebuffer->format) {
  case KSHIM_FB_FORMAT_XRGB8888:
  case KSHIM_FB_FORMAT_ARGB8888:
    Format = SharkyPixelBgrx;
    break;
  case KSHIM_FB_FORMAT_XBGR8888:
  case KSHIM_FB_FORMAT_ABGR8888:
    Format = SharkyPixelRgbx;
    break;
  default:
    return;
  }

  SHARKY_MENU_SPEC Spec = {0};
  Spec.ItemCount = (uint32_t)Context->EntryCount;
  Spec.LangEn = kshim_menu_get_language() != KSHIM_MENU_LANG_ZH_CN;
  SharkyCopyUtf8(Spec.Title, sizeof(Spec.Title), Spec.LangEn ? "Boot Menu" : "启动菜单");
  SharkyCopyUtf8(Spec.HwInfo, sizeof(Spec.HwInfo), "Xiaomi Pad 6S Pro · SM8550");
  SharkyCopyUtf8(Spec.FooterHint, sizeof(Spec.FooterHint), Spec.LangEn
      ? "Volume: Navigate    Power: Select" : "音量键：切换    电源键：确认");

  bool HasAndroid = false;
  bool HasMacOS = false;
  for (size_t Index = 0; Index < Context->EntryCount; ++Index) {
    SHARKY_MENU_ENTRY_DESC *Item = &Spec.Items[Index];
    kshim_menu_role_t Role = Context->Roles[Index];
    const char *Name = Context->Entries[Index];
    if (Role == KSHIM_MENU_ROLE_ANDROID || Role == KSHIM_MENU_ROLE_BASE) {
      Name = Spec.LangEn ? "HyperOS 4" : "澎湃 OS 4";
      Item->Icon = SharkyIconHyperOs;
      HasAndroid = true;
    } else if (strcmp(Name, "macOS") == 0) {
      Name = "macOS V4";
      Item->AccentHex = 0x84D4FFu;
      HasMacOS = true;
    } else {
      Item->Role = SharkyRoleUtility;
      if (Role == KSHIM_MENU_ROLE_ADVANCED && !Spec.LangEn)
        Name = "启动模式";
      if (Role == KSHIM_MENU_ROLE_DEVICE_INFO && !Spec.LangEn)
        Name = "Device info";
      if (Role == KSHIM_MENU_ROLE_OFF || Role == KSHIM_MENU_ROLE_RESTART)
        Item->Icon = SharkyIconPower;
    }
    SharkyCopyUtf8(Item->Label, sizeof(Item->Label), Name);
  }
  if (!HasAndroid || !HasMacOS)
    return;

  mHuanmengFb = (SHARKY_FB){
    (uint32_t *)mFramebuffer->render_address, mFramebuffer->width,
    mFramebuffer->height, mFramebuffer->stride / 4U, Format
  };
  mHuanmengDefault = HasDefault ? (uint32_t)Context->InitialIndex : UINT32_MAX;
  mHuanmengFocus = UINT32_MAX;
  mHuanmengProgress = UINT32_MAX;
  mHuanmengStatus[0] = '\0';
  mHuanmengDrawn = false;
  mHuanmengFocusRect = (SHARKY_RECT){0};
  SharkyComputeLayoutRich(mHuanmengFb.Width, mHuanmengFb.Height, &Spec, &mHuanmengLayout);
}

void kshim_lvgl_huanmeng_draw(kshim_lvgl_t *Context, uint32_t Remaining,
                             uint32_t Timeout, const char *Message)
{
  if (mHuanmengFb.Pixels == NULL)
    return;

  int Index = KshimButtonIndex(lv_group_get_focused((lv_group_t *)Context->Group));
  uint32_t Focus = Index >= 0 && (size_t)Index < Context->EntryCount
      ? (uint32_t)Index : (uint32_t)Context->InitialIndex;
  uint32_t Progress = Timeout ? (uint32_t)((uint64_t)(Remaining / 100U) * 100000U / Timeout) : 0;
  char Status[sizeof(mHuanmengStatus)] = {0};
  if (Message != NULL) {
    if (strcmp(Message, kshim_menu_text(KSHIM_TEXT_BOOTING)) == 0)
      Message = mHuanmengLayout.LangEn ? "Starting" : "正在启动";
    else if (!HuanmengHasSmallGlyphs(Message))
      Message = "Action failed";
    SharkyCopyUtf8(Status, sizeof(Status), Message);
  } else if (Timeout)
    (void)snprintf(Status, sizeof(Status), "%u s", (unsigned)((Remaining + 999U) / 1000U));

  bool FocusChanged = Focus != mHuanmengFocus;
  bool StatusChanged = Progress != mHuanmengProgress || strcmp(Status, mHuanmengStatus) != 0;
  if (mHuanmengDrawn && !FocusChanged && !StatusChanged)
    return;

  if (!mHuanmengDrawn) {
    SHARKY_MENU_SPEC Spec = mHuanmengLayout.Spec;
    SharkyMenuRenderRich(&mHuanmengFb, &Spec, UINT32_MAX, mHuanmengDefault,
                         Progress, Status, SHARKY_COL_STATUS_TX, &mHuanmengLayout);
    mHuanmengDrawn = true;
    kshim_boot_metrics_record_once(KSHIM_BOOT_STAGE_FIRST_FRAME);
  } else if (StatusChanged) {
    SharkyMenuUpdateCountdown(&mHuanmengFb, &mHuanmengLayout, Progress,
                              Status, SHARKY_COL_STATUS_TX, NULL);
  }
  if (FocusChanged)
    HuanmengPaintFocus(Focus);
  mHuanmengFocus = Focus;
  mHuanmengProgress = Progress;
  memcpy(mHuanmengStatus, Status, sizeof(Status));
  kshim_fb_sync();
}
