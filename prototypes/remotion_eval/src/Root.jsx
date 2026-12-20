import React from "react";
import { Composition } from "remotion";
import { DesertRanchScene } from "./DesertRanchScene";

export const Root = () => {
  return (
    <>
      <Composition
        id="CinematicDesertRanch"
        component={DesertRanchScene}
        durationInFrames={150}
        fps={30}
        width={1080}
        height={1920}
      />
    </>
  );
};
