export const INPUT_MODES = ["按阳历", "按阴历"] as const;
export const GENDERS = ["男", "女"] as const;

/** 与 backend/core/constants.py TIAN_GAN 一致 */
export const TIAN_GAN_OPTIONS = [
  "甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸",
] as const;

/** 与 backend/core/constants.py DI_ZHI 一致 */
export const DI_ZHI_OPTIONS = [
  "子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥",
] as const;

/** 农历正月～腊月，下拉展示用（值为 1–12） */
export const LUNAR_MONTH_OPTIONS = [
  { value: 1, label: "一" },
  { value: 2, label: "二" },
  { value: 3, label: "三" },
  { value: 4, label: "四" },
  { value: 5, label: "五" },
  { value: 6, label: "六" },
  { value: 7, label: "七" },
  { value: 8, label: "八" },
  { value: 9, label: "九" },
  { value: 10, label: "十" },
  { value: 11, label: "十一" },
  { value: 12, label: "十二" },
] as const;

export const SHI_CHEN_OPTIONS = [
  "子(23:00-00:59)", "丑(01:00-02:59)", "寅(03:00-04:59)", "卯(05:00-06:59)",
  "辰(07:00-08:59)", "巳(09:00-10:59)", "午(11:00-12:59)", "未(13:00-14:59)",
  "申(15:00-16:59)", "酉(17:00-18:59)", "戌(19:00-20:59)", "亥(21:00-22:59)",
] as const;

/** Reka RadioGroupItem：主题色选中态 + 键盘焦点环 */
export const RADIO_ITEM_CLASS =
  "flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full border-2 border-china-mist bg-white outline-none transition-colors focus-visible:ring-2 focus-visible:ring-china-vermilion focus-visible:ring-offset-2 focus-visible:ring-offset-china-paper data-[state=checked]:border-china-vermilion data-[state=checked]:bg-china-vermilion";
