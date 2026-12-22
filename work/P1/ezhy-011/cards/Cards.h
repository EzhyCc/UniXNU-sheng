// EZHY-011, based on zus12873/SharkyWoA-UEFI-sheng c5d1c5133 (MIT renderer).
#include "SharkyBootMenu.h"
static void PaintCards(SHARKY_FB *fb, unsigned selected, unsigned preferred, const char *status, unsigned progress) {
  SHARKY_MENU_SPEC spec = {0};
  SharkyInitMenuSpec(&spec,0);
  spec.ItemCount=4;
  SharkyCopyUtf8(spec.HwInfo,sizeof(spec.HwInfo),"16 GB 内存  ·  1 TB 存储  ·  SM8550");
  SharkyCopyUtf8(spec.FooterHint,sizeof(spec.FooterHint),"方向键 切换  ·  回车 确认  ·  1-2 直选");
  const char *labels[]={"小米澎湃 OS","macOS","Restart","关机"};
  const char *sub[]={"原厂平板系统","macOS 27.3  ·  UniXNU","",""};
  SHARKY_ICON_KIND icons[]={SharkyIconHyperOs,SharkyIconGeneric,SharkyIconDefault,SharkyIconPower};
  for(unsigned i=0;i<4;i++){
    SHARKY_MENU_ENTRY_DESC *item=&spec.Items[i];
    SharkyCopyUtf8(item->Label,sizeof(item->Label),labels[i]);
    SharkyCopyUtf8(item->Subtitle,sizeof(item->Subtitle),sub[i]);
    item->Role=i<2?SharkyRolePrimary:SharkyRoleUtility;
    item->Icon=icons[i];
    item->Shortcut=i<2?'1'+i:0;
  }
  SharkyMenuRenderRich(fb,&spec,selected,preferred,progress,status,0xE5EEFFu,NULL);
}