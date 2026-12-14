// 同构图城市快切片。所有时间来自 timeline.json（scripts/cut_plan.py 生成），这里只管画。
// 规矩（references/structure.md）：
//  - 每一镜硬切，没有转场；标签和画面同进同出，第一帧就是满的，一动不动。
//  - 标签在画面正中、画高 41% 处，暖白宋体，字距宽。
//  - 镜头内只有极轻的慢推（约 1.8%），快感全靠切。
//  - 全片唯一的淡入是片名，放在标签同一个位置，大一号。
import React from "react";
import {
  AbsoluteFill,
  Audio,
  Freeze,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import tl from "./timeline.json";

type Shot = {
  id: string;
  label: string;
  src: string;
  kind: string;
  from: number;
  dur: number;
  trimBefore?: number;
  tone?: string;
};
type Ending = {
  id: string;
  src: string;
  kind: string;
  from: number;
  dur: number;
  trimBefore?: number;
  freezeAt?: number;
  title: string;
  titleIn: number;
  titleFull: number;
};

const LABEL_Y = 0.41;
const FONT_ZH = '"Songti SC", "STSong", "Noto Serif SC", "Source Han Serif SC", serif';
const FONT_EN = '"Cormorant Garamond", "Baskerville", "Georgia", serif';
const font = tl.lang === "en" ? FONT_EN : FONT_ZH;

// 亮底用深字、暗底用暖白字（原片的「南澳海潮」「海盐」「石雕」都是深字）
const INK = { dark: "#f6ecdc", light: "#3a2a1f" } as const;
const SHADOW = { dark: "0 1px 14px rgba(0,0,0,0.30)", light: "0 1px 10px rgba(255,255,255,0.35)" } as const;

const Label: React.FC<{ text: string; size: number; opacity?: number; tone?: string }> = ({ text, size, opacity = 1, tone }) => (
  <div
    style={{
      position: "absolute",
      left: 0,
      right: 0,
      top: `${LABEL_Y * 100}%`,
      transform: "translateY(-50%)",
      textAlign: "center",
      fontFamily: font,
      fontSize: size,
      fontWeight: 400,
      letterSpacing: tl.lang === "en" ? "0.08em" : "0.16em",
      color: tone === "light" ? INK.light : INK.dark,
      opacity,
      textShadow: tone === "light" ? SHADOW.light : SHADOW.dark,
      whiteSpace: "nowrap",
    }}
  >
    {text}
  </div>
);

const Media: React.FC<{ src: string; kind: string; trimBefore?: number; dur: number; push?: number }> = ({
  src,
  kind,
  trimBefore,
  dur,
  push = 0.018,
}) => {
  const f = useCurrentFrame();
  const s = interpolate(f, [0, Math.max(1, dur)], [1.0, 1.0 + push], { extrapolateRight: "clamp" });
  const style: React.CSSProperties = { width: "100%", height: "100%", objectFit: "cover" };
  return (
    <AbsoluteFill style={{ transform: `scale(${s})`, transformOrigin: "50% 50%" }}>
      {kind === "video" ? (
        <OffthreadVideo src={staticFile(src)} muted trimBefore={trimBefore ?? 0} style={style} />
      ) : (
        <Img src={staticFile(src)} style={style} />
      )}
    </AbsoluteFill>
  );
};

const EndingShot: React.FC<{ e: Ending }> = ({ e }) => {
  const f = useCurrentFrame();
  const op = interpolate(f, [e.titleIn, e.titleFull], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  // 收尾是静图时推得明显一点（约 4%），不然停 4 秒像卡住；是视频时只轻推
  const media = <Media src={e.src} kind={e.kind} trimBefore={e.trimBefore} dur={e.dur} push={e.kind === "video" ? 0.006 : 0.04} />;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000", overflow: "hidden" }}>
      {e.freezeAt !== undefined && f >= e.freezeAt ? <Freeze frame={e.freezeAt}>{media}</Freeze> : media}
      <Label text={e.title} size={tl.titleSize} opacity={op} tone={(e as { tone?: string }).tone} />
    </AbsoluteFill>
  );
};

export const Film: React.FC = () => {
  const shots = tl.shots as Shot[];
  const e = tl.ending as Ending | null;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      {shots.map((s) => (
        <Sequence key={s.id} from={s.from} durationInFrames={s.dur} premountFor={10}>
          <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#000" }}>
            <Media src={s.src} kind={s.kind} trimBefore={s.trimBefore} dur={s.dur} />
            <Label text={s.label} size={tl.labelSize} tone={s.tone} />
          </AbsoluteFill>
        </Sequence>
      ))}
      {e ? (
        <Sequence from={e.from} durationInFrames={e.dur} premountFor={10}>
          <EndingShot e={e} />
        </Sequence>
      ) : null}
      {tl.music ? <Audio src={staticFile(tl.music)} /> : null}
    </AbsoluteFill>
  );
};
