#include <stdio.h>
#include "Cards.h"
static unsigned pixels[2032*3048];
int main(void){
 SHARKY_FB fb={pixels,3048,2032,3048,SharkyPixelBgrx};
 PaintCards(&fb,1,0,"已暂停倒计时  ·  请选择要进入的系统",0);
 return fwrite(pixels,1,sizeof pixels,stdout)!=sizeof pixels;
}