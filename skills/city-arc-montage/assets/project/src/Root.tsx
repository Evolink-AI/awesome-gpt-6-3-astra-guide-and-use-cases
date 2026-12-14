import { Composition } from "remotion";
import { Film } from "./Film";
import tl from "./timeline.json";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Film"
    component={Film}
    durationInFrames={Math.max(1, tl.durationInFrames)}
    fps={tl.fps}
    width={tl.width}
    height={tl.height}
  />
);
