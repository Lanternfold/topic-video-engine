import React from "react";
import { interpolate, staticFile, useCurrentFrame, useVideoConfig, Img } from "remotion";

export const DesertRanchScene = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();

  // Subtle, controlled cinematic camera push-in & vertical drift on the background plate only
  const cameraScale = interpolate(frame, [0, durationInFrames], [1.0, 1.06], {
    extrapolateRight: "clamp",
  });
  const cameraY = interpolate(frame, [0, durationInFrames], [0, -18], {
    extrapolateRight: "clamp",
  });

  // Smooth entrance opacity for forensic telemetry
  const headerOpacity = interpolate(frame, [0, 15], [0, 1], {
    extrapolateRight: "clamp",
  });
  const lowerCardOpacity = interpolate(frame, [10, 30], [0, 1], {
    extrapolateRight: "clamp",
  });
  const lowerCardY = interpolate(frame, [10, 30], [20, 0], {
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "relative",
        width: "100%",
        height: "100%",
        backgroundColor: "#06090e",
        overflow: "hidden",
        fontFamily:
          "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Helvetica Neue', 'Arial', sans-serif",
      }}
    >
      {/* 1. CINEMATIC BACKGROUND PLATE WITH DEDICATED CAMERA MOVEMENT */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: "100%",
          height: "100%",
          transform: `scale(${cameraScale}) translateY(${cameraY}px)`,
          transformOrigin: "center 45%",
          willChange: "transform",
        }}
      >
        <Img
          src={staticFile("ranch_plate.jpg")}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            filter: "contrast(1.08) brightness(0.96) saturate(1.05)",
          }}
        />
      </div>

      {/* 2. ATMOSPHERIC CINEMATIC VIGNETTE & TARGETED SCRIM (PRESERVES CENTER RANCH FOCAL POINT) */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: "100%",
          height: "100%",
          background:
            "linear-gradient(180deg, rgba(6,9,14,0.78) 0%, rgba(6,9,14,0.15) 24%, rgba(6,9,14,0.0) 50%, rgba(6,9,14,0.3) 72%, rgba(6,9,14,0.92) 100%)",
          pointerEvents: "none",
        }}
      />

      {/* 3. FOREGROUND DOCUMENTARY GRAPHICS & TYPOGRAPHY (INDEPENDENT LAYER - NO COLLISION) */}

      {/* Top Header / Metadata Docket */}
      <div
        style={{
          position: "absolute",
          top: 130,
          left: 64,
          right: 64,
          opacity: headerOpacity,
          display: "flex",
          flexDirection: "column",
          gap: 12,
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          {/* Eyebrow & Category */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 10,
            }}
          >
            <div
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                backgroundColor: "#ef4444",
                boxShadow: "0 0 10px rgba(239, 68, 68, 0.8)",
              }}
            />
            <span
              style={{
                fontSize: 18,
                letterSpacing: "0.18em",
                fontWeight: 700,
                color: "#e2e8f0",
                fontFamily: "Menlo, 'SF Pro Mono', monospace",
              }}
            >
              INVESTIGATIVE CASE FILE // 01
            </span>
          </div>

          {/* Explicit Label: Reconstruction */}
          <div
            style={{
              padding: "4px 10px",
              backgroundColor: "rgba(239, 68, 68, 0.15)",
              border: "1px solid rgba(239, 68, 68, 0.4)",
              borderRadius: 3,
            }}
          >
            <span
              style={{
                fontSize: 14,
                letterSpacing: "0.14em",
                fontWeight: 700,
                color: "#f87171",
                fontFamily: "Menlo, 'SF Pro Mono', monospace",
              }}
            >
              HISTORICAL RECONSTRUCTION
            </span>
          </div>
        </div>

        {/* Hairline Rule with Ticks */}
        <div
          style={{
            width: "100%",
            height: 1,
            backgroundColor: "rgba(226, 232, 240, 0.25)",
            position: "relative",
          }}
        >
          <div
            style={{
              position: "absolute",
              left: 0,
              top: -3,
              width: 1,
              height: 7,
              backgroundColor: "#ef4444",
            }}
          />
          <div
            style={{
              position: "absolute",
              right: 0,
              top: -3,
              width: 1,
              height: 7,
              backgroundColor: "#ef4444",
            }}
          />
        </div>

        {/* Location & Coordinate Telemetry */}
        <div
          style={{
            fontSize: 16,
            letterSpacing: "0.12em",
            color: "#94a3b8",
            fontFamily: "Menlo, 'SF Pro Mono', monospace",
          }}
        >
          UINTAH BASIN, UT // 40°15'31"N 109°53'16"W // ELEVATION 5,120 FT
        </div>
      </div>

      {/* Primary Focal Subject in Center is intentionally unobstructed */}

      {/* Bottom Context Card & Story Anchor */}
      <div
        style={{
          position: "absolute",
          bottom: 160,
          left: 64,
          right: 64,
          opacity: lowerCardOpacity,
          transform: `translateY(${lowerCardY}px)`,
          display: "flex",
          flexDirection: "column",
          gap: 16,
        }}
      >
        {/* Topic Badge */}
        <div
          style={{
            alignSelf: "flex-start",
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <span
            style={{
              fontSize: 15,
              letterSpacing: "0.16em",
              fontWeight: 700,
              color: "#f59e0b",
              fontFamily: "Menlo, 'SF Pro Mono', monospace",
            }}
          >
            DIA AAWSAP CONTRACT HHM402-08-C-0072
          </span>
        </div>

        {/* Primary Headline */}
        <h1
          style={{
            margin: 0,
            fontSize: 54,
            fontWeight: 800,
            lineHeight: 1.15,
            letterSpacing: "-0.02em",
            color: "#f8fafc",
            textShadow: "0 4px 16px rgba(0, 0, 0, 0.6)",
          }}
        >
          The 512-Acre Perimeter
        </h1>

        {/* Supporting Context */}
        <p
          style={{
            margin: 0,
            fontSize: 26,
            lineHeight: 1.45,
            color: "#cbd5e1",
            fontWeight: 400,
            maxWidth: "92%",
            textShadow: "0 2px 8px rgba(0, 0, 0, 0.7)",
          }}
        >
          Before defense contractors deployed sensor arrays into the Utah basin,
          the ranch was already an epicenter of unverified anomalous claims.
        </p>

        {/* Clear Attribution / Verification Footnote */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 10,
            paddingTop: 12,
            borderTop: "1px solid rgba(148, 163, 184, 0.2)",
          }}
        >
          <div
            style={{
              width: 4,
              height: 14,
              backgroundColor: "#ef4444",
            }}
          />
          <span
            style={{
              fontSize: 15,
              color: "#94a3b8",
              fontFamily: "Menlo, 'SF Pro Mono', monospace",
              letterSpacing: "0.06em",
            }}
          >
            VISUAL RECONSTRUCTION BASED ON GEOGRAPHIC TOPOGRAPHY // DO NOT CONSTRUE AS CLASSIFIED FOOTAGE
          </span>
        </div>
      </div>
    </div>
  );
};
