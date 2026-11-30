/*
 * 提供锁屏图标使用的 67 像素图标字形。
 * Provides 67-pixel glyphs for lock screen icons.
 *
 * (c) 1998 - 2017 Segger Microcontroller GmbH & Co. KG
 */

#include "GUI.h"

#ifndef GUI_CONST_STORAGE
  #define GUI_CONST_STORAGE const
#endif

extern GUI_CONST_STORAGE GUI_FONT GUI_FontHotone_Ampero_Lock;

GUI_CONST_STORAGE unsigned char acGUI_FontHotone_Ampero_Lock_0030[128] = {
  ________,__XXXXXX,________,________,
  ________,XXXXXXXX,XX______,________,
  ______XX,XXXXXXXX,XXXX____,________,
  _____XXX,XXXXXXXX,XXXXX___,________,
  _____XXX,XX______,XXXXXX__,________,
  ____XXXX,X_______,_XXXXX__,________,
  ____XXXX,________,__XXXXX_,________,
  ___XXXX_,________,___XXXX_,________,
  ___XXXX_,________,___XXXX_,________,
  ___XXXX_,________,___XXXX_,________,
  ___XXXX_,________,________,________,
  ___XXXX_,________,________,________,
  ___XXXX_,________,________,________,
  _XXXXXXX,XXXXXXXX,XXXXXXXX,X_______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXX____X,XXXXXXXX,XX______,
  XXXXXXXX,XX______,XXXXXXXX,XX______,
  XXXXXXXX,X_______,_XXXXXXX,XX______,
  XXXXXXXX,X_______,_XXXXXXX,XX______,
  XXXXXXXX,X_______,_XXXXXXX,XX______,
  XXXXXXXX,X_______,_XXXXXXX,XX______,
  XXXXXXXX,XX______,XXXXXXXX,XX______,
  XXXXXXXX,XXX____X,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  _XXXXXXX,XXXXXXXX,XXXXXXXX,X_______};

GUI_CONST_STORAGE unsigned char acGUI_FontHotone_Ampero_Lock_0031[128] = {
  ________,__XXXXXX,________,________,
  ________,XXXXXXXX,XX______,________,
  ______XX,XXXXXXXX,XXXX____,________,
  _____XXX,XXXXXXXX,XXXXX___,________,
  _____XXX,XX______,XXXXXX__,________,
  ____XXXX,X_______,_XXXXX__,________,
  ____XXXX,________,__XXXXX_,________,
  ___XXXX_,________,___XXXX_,________,
  ___XXXX_,________,___XXXX_,________,
  ___XXXX_,________,___XXXX_,________,
  ___XXXX_,________,___XXXX_,________,
  ___XXXX_,________,___XXXX_,________,
  ___XXXX_,________,___XXXX_,________,
  _XXXXXXX,XXXXXXXX,XXXXXXXX,X_______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXX____X,XXXXXXXX,XX______,
  XXXXXXXX,XX______,XXXXXXXX,XX______,
  XXXXXXXX,X_______,_XXXXXXX,XX______,
  XXXXXXXX,X_______,_XXXXXXX,XX______,
  XXXXXXXX,X_______,_XXXXXXX,XX______,
  XXXXXXXX,X_______,_XXXXXXX,XX______,
  XXXXXXXX,XX______,XXXXXXXX,XX______,
  XXXXXXXX,XXX____X,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  XXXXXXXX,XXXXXXXX,XXXXXXXX,XX______,
  _XXXXXXX,XXXXXXXX,XXXXXXXX,X_______};

GUI_CONST_STORAGE GUI_CHARINFO_EXT GUI_FontHotone_Ampero_Lock_CharInfo[2] = {
   {  26,  32,   3,  22,  32, acGUI_FontHotone_Ampero_Lock_0030 }
  ,{  26,  32,   3,  22,  32, acGUI_FontHotone_Ampero_Lock_0031 }
};

GUI_CONST_STORAGE GUI_FONT_PROP_EXT GUI_FontHotone_Ampero_Lock_Prop1 = {
   0x0030
  ,0x0031
  ,&GUI_FontHotone_Ampero_Lock_CharInfo[  0]
  ,(GUI_CONST_STORAGE GUI_FONT_PROP_EXT *)0
};

GUI_CONST_STORAGE GUI_FONT GUI_FontHotone_Ampero_Lock = {
   GUI_FONTTYPE_PROP_EXT
  ,67
  ,67
  ,1
  ,1
  ,{&GUI_FontHotone_Ampero_Lock_Prop1}
  ,54
  ,1
  ,1
};
