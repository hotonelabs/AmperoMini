/*
 * 提供模式选择控件使用的 67 像素图标字形。
 * Provides 67-pixel glyphs for mode selection controls.
 *
 * (c) 1998 - 2017 Segger Microcontroller GmbH & Co. KG
 */

#include "GUI.h"

#ifndef GUI_CONST_STORAGE
  #define GUI_CONST_STORAGE const
#endif

extern GUI_CONST_STORAGE GUI_FONT GUI_FontHotone_Ampero_Mode_Select;

GUI_CONST_STORAGE unsigned char acGUI_FontHotone_Ampero_Mode_Select_0036[128] = {
  ________,________,X_______,_____X__,
  ________,_______X,XX______,____XXX_,
  ________,______XX,XXX_____,___XXXXX,
  ________,_____XXX,XX______,__XXXXX_,
  ________,____XXXX,X_______,_XXXXX__,
  ________,___XXXXX,________,XXXXX___,
  ________,__XXXXX_,_______X,XXXX____,
  ________,_XXXXX__,______XX,XXX_____,
  ________,XXXXX___,_____XXX,XX______,
  _______X,XXXX____,____XXXX,X_______,
  ______XX,XXX_____,___XXXXX,________,
  _____XXX,XX______,__XXXXX_,________,
  ____XXXX,X_______,_XXXXX__,________,
  ___XXXXX,________,XXXXX___,________,
  __XXXXX_,_______X,XXXX____,________,
  _XXXXX__,______XX,XXX_____,________,
  _XXXXX__,______XX,XXX_____,________,
  __XXXXX_,_______X,XXXX____,________,
  ___XXXXX,________,XXXXX___,________,
  ____XXXX,X_______,_XXXXX__,________,
  _____XXX,XX______,__XXXXX_,________,
  ______XX,XXX_____,___XXXXX,________,
  _______X,XXXX____,____XXXX,X_______,
  ________,XXXXX___,_____XXX,XX______,
  ________,_XXXXX__,______XX,XXX_____,
  ________,__XXXXX_,_______X,XXXX____,
  ________,___XXXXX,________,XXXXX___,
  ________,____XXXX,X_______,_XXXXX__,
  ________,_____XXX,XX______,__XXXXX_,
  ________,______XX,XXX_____,___XXXXX,
  ________,_______X,XX______,____XXX_,
  ________,________,X_______,_____X__};

GUI_CONST_STORAGE unsigned char acGUI_FontHotone_Ampero_Mode_Select_0037[128] = {
  __X_____,_______X,________,________,
  _XXX____,______XX,X_______,________,
  XXXXX___,_____XXX,XX______,________,
  _XXXXX__,______XX,XXX_____,________,
  __XXXXX_,_______X,XXXX____,________,
  ___XXXXX,________,XXXXX___,________,
  ____XXXX,X_______,_XXXXX__,________,
  _____XXX,XX______,__XXXXX_,________,
  ______XX,XXX_____,___XXXXX,________,
  _______X,XXXX____,____XXXX,X_______,
  ________,XXXXX___,_____XXX,XX______,
  ________,_XXXXX__,______XX,XXX_____,
  ________,__XXXXX_,_______X,XXXX____,
  ________,___XXXXX,________,XXXXX___,
  ________,____XXXX,X_______,_XXXXX__,
  ________,_____XXX,XX______,__XXXXX_,
  ________,_____XXX,XX______,__XXXXX_,
  ________,____XXXX,X_______,_XXXXX__,
  ________,___XXXXX,________,XXXXX___,
  ________,__XXXXX_,_______X,XXXX____,
  ________,_XXXXX__,______XX,XXX_____,
  ________,XXXXX___,_____XXX,XX______,
  _______X,XXXX____,____XXXX,X_______,
  ______XX,XXX_____,___XXXXX,________,
  _____XXX,XX______,__XXXXX_,________,
  ____XXXX,X_______,_XXXXX__,________,
  ___XXXXX,________,XXXXX___,________,
  __XXXXX_,_______X,XXXX____,________,
  _XXXXX__,______XX,XXX_____,________,
  XXXXX___,_____XXX,XX______,________,
  _XXX____,______XX,X_______,________,
  __X_____,_______X,________,________};

GUI_CONST_STORAGE GUI_CHARINFO_EXT GUI_FontHotone_Ampero_Mode_Select_CharInfo[2] = {
   {  32,  32,   3,  22,  38, acGUI_FontHotone_Ampero_Mode_Select_0036 }
  ,{  32,  32,   3,  22,  38, acGUI_FontHotone_Ampero_Mode_Select_0037 }
};

GUI_CONST_STORAGE GUI_FONT_PROP_EXT GUI_FontHotone_Ampero_Mode_Select_Prop1 = {
   0x0036
  ,0x0037
  ,&GUI_FontHotone_Ampero_Mode_Select_CharInfo[  0]
  ,(GUI_CONST_STORAGE GUI_FONT_PROP_EXT *)0
};

GUI_CONST_STORAGE GUI_FONT GUI_FontHotone_Ampero_Mode_Select = {
   GUI_FONTTYPE_PROP_EXT
  ,67
  ,67
  ,1
  ,1
  ,{&GUI_FontHotone_Ampero_Mode_Select_Prop1}
  ,54
  ,1
  ,1
};
