/** 与后端 backend/core/constants.py / backend/core/pattern.py 一致的查表与十神（用于前端展示） */

/** 与 backend/core/constants.py TIAN_GAN 顺序一致 */
const TIAN_GAN_ORDER = [
  "甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸",
] as const;

/** 与 backend/core/constants.py DI_ZHI 顺序一致 */
const DI_ZHI_ORDER = [
  "子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥",
] as const;

/** 与 backend/core/constants.py JIA_ZI_LIST 生成规则一致 */
const JIA_ZI_LIST: string[] = (() => {
  const out: string[] = [];
  for (let i = 0; i < 60; i++) {
    out.push(TIAN_GAN_ORDER[i % 10] + DI_ZHI_ORDER[i % 12]);
  }
  return out;
})();

/** 与 backend/core/constants.py _NA_YIN_PAIR_NAMES 一致 */
const NA_YIN_PAIR_NAMES = [
  "海中金",
  "炉中火",
  "大林木",
  "路旁土",
  "剑锋金",
  "山头火",
  "涧下水",
  "城头土",
  "白蜡金",
  "杨柳木",
  "泉中水",
  "屋上土",
  "霹雳火",
  "松柏木",
  "长流水",
  "砂中金",
  "山下火",
  "平地木",
  "壁上土",
  "金箔金",
  "覆灯火",
  "天河水",
  "大驿土",
  "钗钏金",
  "桑柘木",
  "大溪水",
  "沙中土",
  "天上火",
  "石榴木",
  "大海水",
] as const;

const NA_YIN_MAP: Record<string, string> = (() => {
  const m: Record<string, string> = {};
  NA_YIN_PAIR_NAMES.forEach((name, i) => {
    m[JIA_ZI_LIST[i * 2]] = name;
    m[JIA_ZI_LIST[i * 2 + 1]] = name;
  });
  return m;
})();

/** 干支 -> 纳音名（如「山头火」），与后端 backend.core.constants.get_na_yin 一致 */
export function naYinForGanZhi(gz: string): string {
  if (!gz || gz.length < 2) return "";
  return NA_YIN_MAP[gz] || "";
}

/** 与 backend/core/constants.py ZHI_CHONG / ZHI_HAI 及 backend/core/bazi_relations.py 一致 */
const ZHI_CHONG: ReadonlyArray<[string, string]> = [
  ["子", "午"],
  ["丑", "未"],
  ["寅", "申"],
  ["卯", "酉"],
  ["辰", "戌"],
  ["巳", "亥"],
];
const ZHI_HAI: ReadonlyArray<[string, string]> = [
  ["子", "未"],
  ["丑", "午"],
  ["寅", "巳"],
  ["卯", "辰"],
  ["申", "亥"],
  ["酉", "戌"],
];
/** 与 backend/core/constants.py ZHI_PO 一致：子酉、午卯、申巳、寅亥、丑辰、未戌 */
const ZHI_PO: ReadonlyArray<[string, string]> = [
  ["子", "酉"],
  ["午", "卯"],
  ["申", "巳"],
  ["寅", "亥"],
  ["丑", "辰"],
  ["未", "戌"],
];
const ZHI_LIU_HE_REL: ReadonlyArray<[string, string]> = [
  ["子", "丑"],
  ["寅", "亥"],
  ["卯", "戌"],
  ["辰", "酉"],
  ["巳", "申"],
  ["午", "未"],
];
const GAN_WU_HE: ReadonlyArray<[string, string]> = [
  ["甲", "己"],
  ["乙", "庚"],
  ["丙", "辛"],
  ["丁", "壬"],
  ["戊", "癸"],
];
const ZHI_XING_PAIRS: ReadonlyArray<[string, string]> = [
  ["子", "卯"],
  ["卯", "子"],
  ["寅", "巳"],
  ["巳", "寅"],
  ["寅", "申"],
  ["申", "寅"],
  ["巳", "申"],
  ["申", "巳"],
  ["丑", "未"],
  ["未", "丑"],
  ["丑", "戌"],
  ["戌", "丑"],
  ["未", "戌"],
  ["戌", "未"],
];

const ZHI_NAMES_FOUR = ["年支", "月支", "日支", "时支"];

function parseSiZhuGanZhi(siZhuFour: string[]): { gans: string[]; zhis: string[] } {
  const gans: string[] = [];
  const zhis: string[] = [];
  for (let i = 0; i < 4; i++) {
    const gz = siZhuFour[i] || "";
    if (gz.length >= 2) {
      gans.push(gz[0]);
      zhis.push(gz[1]);
    } else if (gz.length === 1) {
      gans.push(gz[0]);
      zhis.push("");
    } else {
      gans.push("");
      zhis.push("");
    }
  }
  return { gans, zhis };
}

function appendZhiPairRelations(
  i: number,
  j: number,
  zi: string,
  zj: string,
  add: (s: string, key: string) => void,
): void {
  for (const [x, y] of ZHI_CHONG) {
    if ((zi === x && zj === y) || (zi === y && zj === x)) {
      add(`${ZHI_NAMES_FOUR[i]}${zi}与${ZHI_NAMES_FOUR[j]}${zj}相冲`, `chong_${i}_${j}`);
    }
  }
  for (const [x, y] of ZHI_HAI) {
    if ((zi === x && zj === y) || (zi === y && zj === x)) {
      add(`${ZHI_NAMES_FOUR[i]}${zi}与${ZHI_NAMES_FOUR[j]}${zj}相害`, `hai_${i}_${j}`);
    }
  }
  for (const [x, y] of ZHI_LIU_HE_REL) {
    if ((zi === x && zj === y) || (zi === y && zj === x)) {
      add(`${ZHI_NAMES_FOUR[i]}${zi}与${ZHI_NAMES_FOUR[j]}${zj}六合`, `liuhe_${i}_${j}`);
    }
  }
  for (const [x, y] of ZHI_PO) {
    if ((zi === x && zj === y) || (zi === y && zj === x)) {
      add(`${ZHI_NAMES_FOUR[i]}${zi}与${ZHI_NAMES_FOUR[j]}${zj}相破`, `po_${i}_${j}`);
    }
  }
  if (zi === zj && (zi === "辰" || zi === "午" || zi === "酉" || zi === "亥")) {
    add(`${ZHI_NAMES_FOUR[i]}${zi}与${ZHI_NAMES_FOUR[j]}${zj}自刑`, `zixing_${i}_${j}`);
  }
  for (const [x, y] of ZHI_XING_PAIRS) {
    if ((zi === x && zj === y) || (zi === y && zj === x)) {
      add(`${ZHI_NAMES_FOUR[i]}${zi}与${ZHI_NAMES_FOUR[j]}${zj}相刑`, `xing_${i}_${j}`);
      break;
    }
  }
}

/**
 * 仅四柱地支：刑、冲、六合、害、破、自刑，与后端 format_zhi_xing_chong_he_hai_po_one_line 一致。
 */
export function formatZhiXingChongHeHaiPoLine(siZhuFour: string[]): string {
  const { zhis } = parseSiZhuGanZhi(siZhuFour);
  const seen = new Set<string>();
  const out: string[] = [];
  const add = (s: string, key: string) => {
    if (seen.has(key)) return;
    seen.add(key);
    out.push(s);
  };
  for (let i = 0; i < 4; i++) {
    for (let j = i + 1; j < 4; j++) {
      const zi = zhis[i];
      const zj = zhis[j];
      if (!zi || !zj) continue;
      appendZhiPairRelations(i, j, zi, zj, add);
    }
  }
  if (!out.length) return "四柱地支无显著刑、冲、合、害、破（含自刑、三刑）关系。";
  return out.join("；");
}

/**
 * 四柱八字刑冲合害（含天干五合、地支刑冲合害破），与后端 bazi_relations.format_bazi_relations_one_line 一致。
 */
export function formatBaziRelationsOneLine(siZhuFour: string[]): string {
  const { gans, zhis } = parseSiZhuGanZhi(siZhuFour);
  const GAN_NAMES = ["年干", "月干", "日干", "时干"];
  const seen = new Set<string>();
  const out: string[] = [];
  const add = (s: string, key: string) => {
    if (seen.has(key)) return;
    seen.add(key);
    out.push(s);
  };

  for (let i = 0; i < 4; i++) {
    for (let j = i + 1; j < 4; j++) {
      const gi = gans[i];
      const gj = gans[j];
      if (gi && gj) {
        for (const [a, b] of GAN_WU_HE) {
          if ((gi === a && gj === b) || (gi === b && gj === a)) {
            add(`${GAN_NAMES[i]}${gi}与${GAN_NAMES[j]}${gj}五合`, `he_gan_${i}_${j}`);
          }
        }
      }
      const zi = zhis[i];
      const zj = zhis[j];
      if (!zi || !zj) continue;
      appendZhiPairRelations(i, j, zi, zj, add);
    }
  }

  if (!out.length) return "四柱干支无显著冲、合、刑、害、破（天干五合同理未见）。";
  return out.join("；");
}

/** 与 backend/core/theory_blocks.py CS_NAMES 一致：阳干顺行、阴干逆行 */
const CHANG_SHENG_NAMES = [
  "长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养",
] as const;

/** 阳干长生起点（与 theory_blocks.YANG_CS_START 一致） */
const YANG_CHANG_SHENG_START: Record<string, string> = {
  甲: "亥", 丙: "寅", 戊: "寅", 庚: "巳", 壬: "申",
};
/** 阴干长生起点（与 theory_blocks.YIN_CS_START 一致） */
const YIN_CHANG_SHENG_START: Record<string, string> = {
  乙: "午", 丁: "酉", 己: "酉", 辛: "子", 癸: "卯",
};

const TIAN_GAN_WUXING: Record<string, string> = {
  甲: "木", 乙: "木", 丙: "火", 丁: "火", 戊: "土", 己: "土",
  庚: "金", 辛: "金", 壬: "水", 癸: "水",
};

const TIAN_GAN_YINYANG: Record<string, number> = {
  甲: 1, 乙: 0, 丙: 1, 丁: 0, 戊: 1, 己: 0,
  庚: 1, 辛: 0, 壬: 1, 癸: 0,
};

/** 地支五行（与 backend/core/constants.py DI_ZHI_WUXING 一致） */
const DI_ZHI_WUXING: Record<string, string> = {
  子: "水", 丑: "土", 寅: "木", 卯: "木", 辰: "土", 巳: "火",
  午: "火", 未: "土", 申: "金", 酉: "金", 戌: "土", 亥: "水",
};

/** 地支阴阳：阳=1 阴=0 */
const DI_ZHI_YINYANG: Record<string, number> = {
  子: 1, 丑: 0, 寅: 1, 卯: 0, 辰: 1, 巳: 0,
  午: 1, 未: 0, 申: 1, 酉: 0, 戌: 1, 亥: 0,
};

const WUXING_SHENG: Record<string, string> = {
  木: "火", 火: "土", 土: "金", 金: "水", 水: "木",
};

const WUXING_KE: Record<string, string> = {
  木: "土", 土: "水", 水: "火", 火: "金", 金: "木",
};

export const ZANG_GAN: Record<string, string[]> = {
  子: ["癸"],
  丑: ["己", "癸", "辛"],
  寅: ["甲", "丙", "戊"],
  卯: ["乙"],
  辰: ["戊", "乙", "癸"],
  巳: ["丙", "庚", "戊"],
  午: ["丁", "己"],
  未: ["己", "丁", "乙"],
  申: ["庚", "壬", "戊"],
  酉: ["辛"],
  戌: ["戊", "辛", "丁"],
  亥: ["壬", "甲"],
};

function wuxingSheng(wx: string): string {
  return WUXING_SHENG[wx] || "";
}

function wuxingKe(wx: string): string {
  return WUXING_KE[wx] || "";
}

function getWuxingGan(gan: string): string {
  return TIAN_GAN_WUXING[gan] || "";
}

export function getShiShen(riGan: string, otherGan: string): string {
  if (!riGan || !otherGan) return "";
  const riWx = getWuxingGan(riGan);
  const otherWx = getWuxingGan(otherGan);
  const riYy = TIAN_GAN_YINYANG[riGan] ?? 0;
  const otherYy = TIAN_GAN_YINYANG[otherGan] ?? 0;
  if (!riWx || !otherWx) return "";
  if (otherWx === riWx) {
    return riYy === otherYy ? "比肩" : "劫财";
  }
  if (wuxingSheng(riWx) === otherWx) {
    return riYy === otherYy ? "食神" : "伤官";
  }
  if (wuxingKe(riWx) === otherWx) {
    return riYy === otherYy ? "偏财" : "正财";
  }
  if (wuxingKe(otherWx) === riWx) {
    return riYy === otherYy ? "七杀" : "正官";
  }
  if (wuxingSheng(otherWx) === riWx) {
    return riYy === otherYy ? "偏印" : "正印";
  }
  return "";
}

/**
 * 地支相对日主的十神：五行取地支本象（DI_ZHI_WUXING），正偏取地支阴阳（DI_ZHI_YINYANG）与日主天干阴阳比较。
 * 若误用支中本气天干的阴阳（如亥中壬为阳），会把「甲日亥支」印误判为偏印；应以亥为阴支论，阳干甲遇阴支亥之印为正印。
 */
export function getShiShenForZhi(riGan: string, zhi: string): string {
  if (!riGan || !zhi) return "";
  const riWx = getWuxingGan(riGan);
  const otherWx = getZhiWuXing(zhi);
  const riYy = TIAN_GAN_YINYANG[riGan] ?? 0;
  const otherYy = DI_ZHI_YINYANG[zhi] ?? 0;
  if (!riWx || !otherWx) return "";
  if (otherWx === riWx) {
    return riYy === otherYy ? "比肩" : "劫财";
  }
  if (wuxingSheng(riWx) === otherWx) {
    return riYy === otherYy ? "食神" : "伤官";
  }
  if (wuxingKe(riWx) === otherWx) {
    return riYy === otherYy ? "偏财" : "正财";
  }
  if (wuxingKe(otherWx) === riWx) {
    return riYy === otherYy ? "七杀" : "正官";
  }
  if (wuxingSheng(otherWx) === riWx) {
    return riYy === otherYy ? "偏印" : "正印";
  }
  return "";
}

/** 日主字段如「庚金」取日干一字 */
export function parseRiGan(riZhuText: string): string {
  if (!riZhuText) return "";
  return riZhuText.trim()[0] || "";
}

/** 柱上天干十神：日柱天干显示「日主」 */
export function shiShenForPillarStem(riGan: string, gan: string, pillarIndex: number): string {
  if (!gan) return "";
  if (pillarIndex === 2 && gan === riGan) return "日主";
  return getShiShen(riGan, gan) || "";
}

export function getZangGanForZhi(zhi: string): string[] {
  return ZANG_GAN[zhi] || [];
}

/** 地支本气：藏干列表首字（与《四柱预测学》藏干表本气一致） */
export function getBenQiZangGan(zhi: string): string {
  const z = getZangGanForZhi(zhi);
  return z[0] || "";
}

/** 四柱地支格顶栏十神：地支五行 + 地支阴阳（见 getShiShenForZhi） */
export function shiShenForBranchBenQi(riGan: string, branch: string): string {
  if (!riGan || !branch) return "";
  return getShiShenForZhi(riGan, branch) || "";
}

export function getGanWuXing(gan: string): string {
  return TIAN_GAN_WUXING[gan] || "";
}

export function getZhiWuXing(zhi: string): string {
  return DI_ZHI_WUXING[zhi] || "";
}

/** 阳=true 阴=false；无此字返回 null */
export function isGanYang(gan: string): boolean | null {
  if (!gan) return null;
  const v = TIAN_GAN_YINYANG[gan];
  if (v === undefined) return null;
  return v === 1;
}

export function isZhiYang(zhi: string): boolean | null {
  if (!zhi) return null;
  const v = DI_ZHI_YINYANG[zhi];
  if (v === undefined) return null;
  return v === 1;
}

/**
 * 某天干在指定地支的十二长生（寄生十二宫）。
 * 与后端 backend/core/theory_blocks._changsheng_for_gan_zhi 算法一致。
 */
export function changShengForGanZhi(gan: string, zhi: string): string {
  if (!gan || !zhi) return "";
  const zi = DI_ZHI_ORDER.indexOf(zhi as (typeof DI_ZHI_ORDER)[number]);
  if (zi < 0) return "";
  const isYang = TIAN_GAN_YINYANG[gan] === 1;
  if (isYang) {
    const start = YANG_CHANG_SHENG_START[gan];
    if (!start) return "";
    const si = DI_ZHI_ORDER.indexOf(start as (typeof DI_ZHI_ORDER)[number]);
    if (si < 0) return "";
    const step = (zi - si + 12) % 12;
    return CHANG_SHENG_NAMES[step];
  }
  const start = YIN_CHANG_SHENG_START[gan];
  if (!start) return "";
  const si = DI_ZHI_ORDER.indexOf(start as (typeof DI_ZHI_ORDER)[number]);
  if (si < 0) return "";
  const step = (si - zi + 12) % 12;
  return CHANG_SHENG_NAMES[step];
}

/** 四柱格侧十二长生：chip 样式，文字竖排（vertical-rl） */
export function changShengChipClass(): string {
  return [
    "inline-flex max-h-[3.5rem] min-h-0 min-w-[1.05rem] max-w-[1.65rem] shrink-0",
    "items-center justify-center overflow-hidden rounded border px-px py-1",
    "border-china-indigo/40 bg-china-indigo/12 text-center text-[10px] font-semibold",
    "leading-none tracking-tight text-china-ink shadow-guo-sm [writing-mode:vertical-rl]",
    "md:max-w-[1.75rem] md:text-[11px]",
  ].join(" ");
}
