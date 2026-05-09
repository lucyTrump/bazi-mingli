# -*- coding: utf-8 -*-
"""
四柱排盘：年柱、月柱、日柱、时柱；大运、小运、胎元、命宫
使用 lunar-python 获取八字（按节气），并实现大运、胎元、命宫
"""

import json
from datetime import datetime, date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import constants as C

# 《四柱预测学》命宫表：data/minggong.json
_MING_GONG_TABLE_CACHE: Optional[Dict[str, Dict[str, str]]] = None

# 书中地支编号：寅=1 … 丑=12（与 minggong.json note 一致）
_ZHI_BOOK_NUM = {
    "寅": 1, "卯": 2, "辰": 3, "巳": 4, "午": 5, "未": 6,
    "申": 7, "酉": 8, "戌": 9, "亥": 10, "子": 11, "丑": 12,
}
_NUM_TO_ZHI = {v: k for k, v in _ZHI_BOOK_NUM.items()}


def _load_ming_gong_table() -> Dict[str, Dict[str, str]]:
    global _MING_GONG_TABLE_CACHE
    if _MING_GONG_TABLE_CACHE is not None:
        return _MING_GONG_TABLE_CACHE
    path = Path(__file__).resolve().parent.parent / "data" / "minggong.json"
    try:
        with open(path, encoding="utf-8") as f:
            data: Any = json.load(f)
        _MING_GONG_TABLE_CACHE = data.get("ming_gong_table") or {}
    except (OSError, json.JSONDecodeError, TypeError):
        _MING_GONG_TABLE_CACHE = {}
    return _MING_GONG_TABLE_CACHE


def _ming_gong_zhi_by_formula(yue_zhi: str, shi_zhi: str) -> str:
    """命宫地支数 = 26 - (月支数 + 时支数)，结果 >12 则减 12（见 minggong.json）。"""
    a = _ZHI_BOOK_NUM.get(yue_zhi, 1)
    b = _ZHI_BOOK_NUM.get(shi_zhi, 1)
    n = 26 - (a + b)
    while n > 12:
        n -= 12
    while n < 1:
        n += 12
    return _NUM_TO_ZHI.get(n, "寅")


def get_ming_gong_zhi_from_table(yue_zhi: str, shi_zhi: str) -> str:
    """由月支、时支查命宫地支；表缺项时用公式兜底。"""
    row = _load_ming_gong_table().get(yue_zhi) or {}
    zhi = row.get(shi_zhi)
    if zhi:
        return zhi
    return _ming_gong_zhi_by_formula(yue_zhi, shi_zhi)

# 12 节令（月令分界）：顺逆排大运均以节为界
JIE_ORDER = ["立春", "惊蛰", "清明", "立夏", "芒种", "小暑", "立秋", "白露", "寒露", "立冬", "大雪", "小寒"]

# 可选：lunar_python 用于公历转农历与八字（按节气）；若无则用纯 Python 近似排盘
try:
    from lunar_python import Solar  # noqa: F401
    HAS_LUNAR = True
except ImportError:
    HAS_LUNAR = False


def _solar_to_ganzhi_by_lunar(solar_year: int, solar_month: int, solar_day: int, hour: int, minute: int = 0) -> List[str]:
    """使用 lunar_python 将公历转为八字（年月日时干支）。月按节气。"""
    try:
        from lunar_python import Solar, Lunar
        solar = Solar.fromYmd(solar_year, solar_month, solar_day)
        lunar = solar.getLunar()
        ygz = lunar.getYearInGanZhi()
        mgz = lunar.getMonthInGanZhi()
        dgz = lunar.getDayInGanZhi()
        day_gan = dgz[0]
        hi = hour // 2
        if hi >= 12:
            hi = 0
        h_gan = C.get_hour_gan(day_gan, hi)
        h_zhi = C.HOUR_ZHI[hi]
        tgz = h_gan + h_zhi
        return [ygz, mgz, dgz, tgz]
    except Exception:
        return []


def _get_ganzhi_from_date(year: int, month: int, day: int, hour: int, minute: int = 0) -> List[str]:
    """不依赖 lunar 的简易排盘：仅用日柱干支表 + 年上起月、日上起时（按公历近似，不按节气）。"""
    # 六十甲子日序：需要知道某公历日的日柱。可用基准日推算：2000-01-01 庚辰日
    base = datetime(2000, 1, 1)
    from datetime import date
    d = date(year, month, day)
    delta = (d - base.date()).days
    day_idx = delta % 60
    dgz = C.JIA_ZI_LIST[day_idx]
    day_gan = dgz[0]

    # 年柱：公历元旦后到次年立春前仍用上年干支（简化：按公历年）
    # 更严谨需查立春；此处用 (year-4)%60 近似年干支（如 2024 甲辰）
    year_idx = (year - 4) % 60
    ygz = C.JIA_ZI_LIST[year_idx]

    # 月柱：按节气月（正月立春起）。简化：用 month 当作节气月
    year_gan = ygz[0]
    month_zhi_idx = (month - 1) % 12  # 寅=0 即正月
    month_gan = C.get_month_gan(year_gan, month_zhi_idx + 1)
    month_zhi = C.MONTH_ZHI[month_zhi_idx]
    mgz = month_gan + month_zhi

    # 时柱
    hi = hour // 2
    if hi >= 12:
        hi = 0
    h_gan = C.get_hour_gan(day_gan, hi)
    h_zhi = C.HOUR_ZHI[hi]
    tgz = h_gan + h_zhi
    return [ygz, mgz, dgz, tgz]


def get_si_zhu(
    year: int, month: int, day: int,
    hour: int, minute: int = 0,
    use_lunar: bool = True
) -> List[str]:
    """
    排四柱。返回 [年干支, 月干支, 日干支, 时干支]。
    use_lunar=True 时使用 lunar_python（按节气）；否则用公历近似。
    """
    if use_lunar and HAS_LUNAR:
        lst = _solar_to_ganzhi_by_lunar(year, month, day, hour, minute)
        if lst:
            return lst
    return _get_ganzhi_from_date(year, month, day, hour, minute)


def get_lunar_birth(year: int, month: int, day: int, hour: int) -> dict:
    """
    根据公历出生时间返回阴历（农历）出生信息。
    返回 {"年": "一九九〇", "月": "四月", "日": "廿一", "时辰": "巳时", "文本": "一九九〇年四月廿一 巳时" }，
    若无法转换则返回空 dict。
    """
    try:
        from lunar_python import Solar
        solar = Solar.fromYmd(year, month, day)
        lunar = solar.getLunar()
        y_cn = lunar.getYearInChinese()
        m_cn = lunar.getMonthInChinese()
        d_cn = lunar.getDayInChinese()
        if m_cn and "月" not in m_cn:
            m_cn = m_cn + "月"
        hi = hour // 2
        if hi >= 12:
            hi = 0
        shi_cn = C.HOUR_ZHI[hi] + "时"
        text = f"{y_cn}年{m_cn}{d_cn} {shi_cn}"
        return {"年": y_cn, "月": m_cn, "日": d_cn, "时辰": shi_cn, "文本": text}
    except Exception:
        return {}


def lunar_to_solar(
    lunar_year: int, lunar_month: int, lunar_day: int, leap_month: bool = False
) -> Optional[Tuple[int, int, int]]:
    """
    阴历转公历。返回 (年, 月, 日) 或 None。
    leap_month=True 表示该月为闰月（部分 lunar 库版本支持）。
    """
    try:
        from lunar_python import Lunar
        try:
            lunar = Lunar.fromYmd(lunar_year, lunar_month, lunar_day, leap_month)
        except TypeError:
            lunar = Lunar.fromYmd(lunar_year, lunar_month, lunar_day)
        solar = lunar.getSolar()
        return (solar.getYear(), solar.getMonth(), solar.getDay())
    except Exception:
        return None


def get_lunar_month_day_cn(lunar_year: int, lunar_month: int, lunar_day: int, leap_month: bool = False) -> dict:
    """根据阴历年月日得到中文表示（用于阴历输入时的显示）。"""
    try:
        from lunar_python import Lunar
        try:
            lunar = Lunar.fromYmd(lunar_year, lunar_month, lunar_day, leap_month)
        except TypeError:
            lunar = Lunar.fromYmd(lunar_year, lunar_month, lunar_day)
        y_cn = lunar.getYearInChinese()
        m_cn = lunar.getMonthInChinese()
        d_cn = lunar.getDayInChinese()
        if m_cn and "月" not in m_cn:
            m_cn = m_cn + "月"
        return {"年": y_cn, "月": m_cn, "日": d_cn}
    except Exception:
        return {}


def _qi_yun_sui(birth_year: int, birth_month: int, birth_day: int, forward: bool) -> Optional[float]:
    """
    起运岁数：从出生日到下一节气（顺排）或上一节气（逆排）的天数 ÷ 3。
    依据《四柱预测学》第七章：每3天1岁，余数按比例折算。
    若无法取得节气则返回 None（调用方用 1 岁起运）。
    """
    try:
        from lunar_python import Solar, Lunar
        solar = Solar.fromYmd(birth_year, birth_month, birth_day)
        lunar = solar.getLunar()
        table = lunar.getJieQiTable()
        # 收集当年 12 节 的公历日期（小寒可能在去年）
        jie_dates = []
        for name in JIE_ORDER:
            if name not in table:
                continue
            jq = table[name]
            jie_dates.append((date(jq.getYear(), jq.getMonth(), jq.getDay()), name))
        jie_dates.sort(key=lambda x: x[0])
        # 逆排且出生在 1 月：上一节可能是去年大雪，补入上年 12 节中最后一个
        if not forward and birth_month == 1 and birth_day < 15:
            try:
                solar_prev = Solar.fromYmd(birth_year - 1, 12, 1)
                t_prev = solar_prev.getLunar().getJieQiTable()
                if "大雪" in t_prev:
                    jq = t_prev["大雪"]
                    jie_dates.insert(0, (date(jq.getYear(), jq.getMonth(), jq.getDay()), "大雪"))
            except Exception:
                pass
        birth = date(birth_year, birth_month, birth_day)
        if forward:
            # 顺排：下一个节气的日期
            next_jie = next((d for d, _ in jie_dates if d > birth), None)
            if next_jie is None:
                # 当年无下一节，取下年立春
                try:
                    solar_next = Solar.fromYmd(birth_year + 1, 1, 1)
                    table_next = solar_next.getLunar().getJieQiTable()
                    if "立春" in table_next:
                        jq = table_next["立春"]
                        next_jie = date(jq.getYear(), jq.getMonth(), jq.getDay())
                except Exception:
                    return None
            delta = (next_jie - birth).days
        else:
            # 逆排：上一个节气的日期
            prev_jie = next((d for d, _ in reversed(jie_dates) if d < birth), None)
            if prev_jie is None:
                try:
                    solar_prev = Solar.fromYmd(birth_year - 1, 12, 1)
                    table_prev = solar_prev.getLunar().getJieQiTable()
                    if "小寒" in table_prev:
                        jq = table_prev["小寒"]
                        prev_jie = date(jq.getYear(), jq.getMonth(), jq.getDay())
                    elif "大雪" in table_prev:
                        jq = table_prev["大雪"]
                        prev_jie = date(jq.getYear(), jq.getMonth(), jq.getDay())
                except Exception:
                    return None
            delta = (birth - prev_jie).days
        return round(delta / 3.0, 2)
    except Exception:
        return None


def get_da_yun(
    nian_zhu: str, yue_zhu: str,
    gender: str,
    birth_year: int, birth_month: int, birth_day: int,
    forward: Optional[bool] = None
) -> List[Tuple[str, int, int]]:
    """
    排大运。每步十年。
    依据《四柱预测学》第七章：
    - 男阳年顺排、男阴年逆排；女阳年逆排、女阴年顺排。
    - 阳男阴女：从月柱顺排下一支起运；阴男阳女：从月柱逆排上一支起运。
    - 起运岁数：从出生日到下一节气（顺排）或上一节气（逆排）的天数 ÷ 3。
    返回列表 [(干支, 起岁, 止岁), ...]，最多 8 步。
    """
    year_gan = nian_zhu[0]
    is_yang_year = C.is_yang_gan(year_gan)
    if forward is None:
        if gender == "男":
            forward = is_yang_year
        else:
            forward = not is_yang_year
    qi_yun = _qi_yun_sui(birth_year, birth_month, birth_day, forward)
    if qi_yun is None:
        qi_yun = 1.0
    # 起运岁数取整：不足1岁按1岁起运，否则进一（如 7.33 岁 → 8 岁起运）
    if qi_yun <= 0:
        start_base = 1
    elif qi_yun < 1:
        start_base = 1
    else:
        start_base = int(qi_yun) + (1 if qi_yun > int(qi_yun) else 0)
    yue_idx = C.JIA_ZI_LIST.index(yue_zhu) if yue_zhu in C.JIA_ZI_LIST else 0
    result = []
    for i in range(1, 9):
        if forward:
            idx = (yue_idx + i) % 60
        else:
            idx = (yue_idx - i) % 60
        ganzi = C.JIA_ZI_LIST[idx]
        start_age = start_base + (i - 1) * 10
        end_age = start_age + 9
        result.append((ganzi, start_age, end_age))
    return result


def get_xiao_yun(
    yue_zhu: str,
    gender: str,
    nian_zhu: str,
    forward: Optional[bool] = None
) -> List[Tuple[int, str]]:
    """
    小运：每年一运。从月柱起，顺逆同大运。
    返回 [(虚岁, 干支), ...]，示例取前若干年。
    """
    year_gan = nian_zhu[0]
    is_yang_year = C.is_yang_gan(year_gan)
    if forward is None:
        forward = (gender == "男") == is_yang_year
    yue_idx = C.JIA_ZI_LIST.index(yue_zhu) if yue_zhu in C.JIA_ZI_LIST else 0
    result = []
    for age in range(1, 6):
        if forward:
            idx = (yue_idx + age) % 60
        else:
            idx = (yue_idx - age) % 60
        result.append((age, C.JIA_ZI_LIST[idx]))
    return result


def get_tai_yuan(yue_zhu: str) -> str:
    """胎元 = 月柱 + 3 个月（顺推干支）"""
    idx = C.JIA_ZI_LIST.index(yue_zhu) if yue_zhu in C.JIA_ZI_LIST else 0
    return C.JIA_ZI_LIST[(idx + 3) % 60]


def get_ming_gong(month_zhi: str, hour_zhi: str) -> str:
    """命宫地支：`data/minggong.json` 对照表（月支×时支）。"""
    return get_ming_gong_zhi_from_table(month_zhi, hour_zhi)


def get_ming_gong_full(yue_zhu: str, shi_zhu: str, nian_gan: str) -> str:
    """
    命宫完整干支。
    地支：minggong.json 命宫表。
    天干：年上起月法——正月寅，寅月干由年干定（YEAR_TO_MONTH_STEM），
    顺推至命宫地支相对寅的步数，与排月柱天干相同。
    """
    yue_zhi = yue_zhu[1]
    shi_zhi = shi_zhu[1]
    ming_gong_zhi = get_ming_gong_zhi_from_table(yue_zhi, shi_zhi)
    zhi_list = C.DI_ZHI
    ming_gong_zhi_idx = zhi_list.index(ming_gong_zhi)
    jia_idx = C.TIAN_GAN.index(C.YEAR_TO_MONTH_STEM.get(nian_gan, "丙"))
    yi_idx = zhi_list.index("寅")
    offset = (ming_gong_zhi_idx - yi_idx) % 12
    ming_gong_gan = C.TIAN_GAN[(jia_idx + offset) % 10]
    return ming_gong_gan + ming_gong_zhi


class BaziChart:
    """四柱命盘：四柱、大运、小运、胎元、命宫及基本信息。"""

    def __init__(
        self,
        year: int, month: int, day: int,
        hour: int, minute: int = 0,
        gender: str = "男",
        use_lunar: bool = True
    ):
        self.birth = (year, month, day, hour, minute)
        self.gender = gender
        self.si_zhu = get_si_zhu(year, month, day, hour, minute, use_lunar)
        self.nian_zhu = self.si_zhu[0]
        self.yue_zhu = self.si_zhu[1]
        self.ri_zhu = self.si_zhu[2]
        self.shi_zhu = self.si_zhu[3]
        self.ri_gan = self.ri_zhu[0]
        self.ri_zhi = self.ri_zhu[1]
        self.yue_zhi = self.yue_zhu[1]

        self.da_yun = get_da_yun(
            self.nian_zhu, self.yue_zhu, gender,
            year, month, day
        )
        self.xiao_yun = get_xiao_yun(self.yue_zhu, gender, self.nian_zhu)
        self.tai_yuan = get_tai_yuan(self.yue_zhu)
        self.ming_gong = get_ming_gong_full(
            self.yue_zhu, self.shi_zhu, self.nian_zhu[0]
        )

    def __repr__(self):
        return " ".join(self.si_zhu)

    def get_liu_nian(self, current_year: int) -> str:
        """当前年的流年干支"""
        # 流年 = 该年春节后（或立春后）的年干支
        year_gan = (current_year - 4) % 10
        year_zhi = (current_year - 4) % 12
        return C.TIAN_GAN[year_gan] + C.DI_ZHI[year_zhi]
