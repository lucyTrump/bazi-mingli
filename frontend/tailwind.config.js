/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{vue,js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        /** 国风主色（与 chinese-style-vue-ui Skill 对齐）：宣纸、墨、朱砂、青绿、鎏金、卷轴边 */
        china: {
          paper: "#F8F1E9",
          ink: "#1A1A1A",
          vermilion: "#C84B4B",
          indigo: "#546E64",
          amber: "#E8B923",
          mist: "#D4C3A8",
          jade: "#5C7A6F",
        },
        /** 五行展示用（Skill：木翠绿、火朱、水靛、金鎏、土赭） */
        wuxing: {
          wood: "#4A7043",
          fire: "#C84B4B",
          water: "#3D4F7C",
          metal: "#C9A227",
          earth: "#A67C52",
        },
      },
      boxShadow: {
        guo: "0 4px 20px -4px rgba(26, 26, 26, 0.1), 0 2px 8px -2px rgba(26, 26, 26, 0.06)",
        "guo-sm": "0 2px 12px -2px rgba(26, 26, 26, 0.08)",
      },
      fontFamily: {
        /** 标题/序跋：宋体衬线（Skill） */
        serif: ['"Noto Serif SC"', '"Songti SC"', "STSong", "SimSun", "serif"],
        /** 正文：楷体古籍感 */
        traditional: [
          '"LXGW WenKai"',
          '"Noto Serif SC"',
          "STKaiti",
          "Kaiti SC",
          "STSong",
          "Songti SC",
          "serif",
        ],
        /** 栏目标题：匾式行书（Ma Shan Zheng，SIL OFL 1.1，可商用） */
        seal: ['"Ma Shan Zheng"', '"LXGW WenKai"', "KaiTi", "Kaiti SC", "serif"],
        /**
         * 四柱天干、地支、藏干：马善政楷书；授权同 seal（SIL OFL 1.1）。
         * 勿随意替换为无明确商用授权的书法字库。
         */
        brush: ['"Ma Shan Zheng"', '"LXGW WenKai"', "KaiTi", "Kaiti SC", "serif"],
      },
      letterSpacing: {
        plaque: "0.18em",
        heading: "0.1em",
        loosecn: "0.04em",
      },
      lineHeight: {
        ancient: "1.85",
      },
    },
  },
  plugins: [],
};
