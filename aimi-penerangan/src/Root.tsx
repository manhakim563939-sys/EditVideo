import React from "react";
import { Composition } from "remotion";
import { Main } from "./Main";
import data from "./edits.json";

export const RemotionRoot: React.FC = () => (
  <>
    {Object.entries(data.edits).map(([name, e]) => (
      <Composition key={name} id={name} component={Main} defaultProps={{ name }} durationInFrames={Math.ceil((e.dur + data.endCard) * data.fps)} fps={data.fps} width={1080} height={1920} />
    ))}
  </>
);
