"""Optional Edge TTS narration generation with word-timed scene captions.

Install the optional dependency with: pip install -r requirements-narration.txt
The core renderer does not require this package unless narration generation is used.
"""
import argparse
import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import shutil
import subprocess

TICKS_PER_SECOND = 10_000_000


def _fallback_synthesize_local(text: str, output_path: Path) -> Tuple[List[Dict[str, Any]], float]:
    """Fallback local speech synthesis using macOS say + ffmpeg when edge_tts is unavailable."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_aiff = output_path.with_suffix(".aiff")
    say_bin = shutil.which("say")
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")

    if not say_bin or not ffmpeg_bin or not ffprobe_bin:
        raise RuntimeError("Local speech synthesis fallback requires 'say', 'ffmpeg', and 'ffprobe'")

    # Synthesize AIFF
    subprocess.run([say_bin, "-o", str(temp_aiff), text], check=True, capture_output=True)

    # Convert to MP3
    subprocess.run([ffmpeg_bin, "-y", "-i", str(temp_aiff), str(output_path)], check=True, capture_output=True)
    if temp_aiff.exists():
        temp_aiff.unlink()

    # Get exact audio duration
    probe_res = subprocess.run(
        [ffprobe_bin, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(output_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    total_duration = float(probe_res.stdout.strip())

    # Build proportional word boundary events from actual speech duration
    words_list = text.split()
    total_words = max(1, len(words_list))
    word_dur_ticks = int((total_duration / total_words) * TICKS_PER_SECOND)

    words = []
    for i, w in enumerate(words_list):
        offset = i * word_dur_ticks
        words.append({
            "text": w,
            "offset": offset,
            "duration": word_dur_ticks,
        })

    return group_word_boundaries(words), total_duration


def group_word_boundaries(words: List[Dict[str, Any]], max_words: int = 5,
                          max_duration: float = 2.5, max_pause: float = 0.35) -> List[Dict[str, Any]]:
    """Group TTS word-boundary events into readable caption chunks."""
    if max_words < 1 or max_duration <= 0:
        raise ValueError("max_words and max_duration must be positive")
    captions: List[Dict[str, Any]] = []
    chunk: List[Dict[str, Any]] = []

    def flush() -> None:
        if not chunk:
            return
        start = max(0.0, chunk[0]["offset"] / TICKS_PER_SECOND)
        end = max(start, (chunk[-1]["offset"] + chunk[-1]["duration"]) / TICKS_PER_SECOND)
        text = " ".join(item["text"].strip() for item in chunk if item["text"].strip())
        for punctuation in (",", ".", ";", ":", "!", "?"):
            text = text.replace(" " + punctuation, punctuation)
        if text and end > start:
            captions.append({"start": round(start, 3), "end": round(end, 3), "text": text})
        chunk.clear()

    for word in words:
        if not word.get("text") or word.get("duration", 0) <= 0:
            continue
        if chunk:
            chunk_start = chunk[0]["offset"] / TICKS_PER_SECOND
            chunk_prev_end = (chunk[-1]["offset"] + chunk[-1]["duration"]) / TICKS_PER_SECOND
            word_start = word["offset"] / TICKS_PER_SECOND
            proposed_end = (word["offset"] + word["duration"]) / TICKS_PER_SECOND
            current_text = " ".join(item["text"].strip() for item in chunk if item["text"].strip())
            if (len(chunk) >= max_words or proposed_end - chunk_start > max_duration
                    or (word_start - chunk_prev_end) > max_pause
                    or current_text.rstrip().endswith((".", "!", "?", ";", ":"))):
                flush()
        chunk.append(word)
    flush()
    return captions


async def synthesize_scene(text: str, voice: str, output_path: Path,
                           rate: Optional[str] = None) -> Tuple[List[Dict[str, Any]], float]:
    """Synthesize one scene and return caption chunks and speech end time."""
    captions, speech_end, _ = await synthesize_scene_words(text, voice, output_path, rate=rate)
    return captions, speech_end


async def synthesize_scene_words(text: str, voice: str, output_path: Path,
                                 rate: Optional[str] = None) -> Tuple[List[Dict[str, Any]], float, List[Dict[str, Any]]]:
    """Synthesize one scene and return caption chunks, speech end time, and raw word events."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        import edge_tts
        kwargs = {"boundary": "WordBoundary"}
        if rate:
            kwargs["rate"] = rate
        communicator = edge_tts.Communicate(text, voice, **kwargs)
        words: List[Dict[str, Any]] = []
        speech_end = 0.0
        with output_path.open("wb") as audio_file:
            async for event in communicator.stream():
                if event["type"] == "audio":
                    audio_file.write(event["data"])
                elif event["type"] == "WordBoundary":
                    data = event.get("data", event)
                    item = {
                        "text": str(data.get("text", "")),
                        "offset": int(data.get("offset", 0)),
                        "duration": int(data.get("duration", 0)),
                    }
                    words.append(item)
                    speech_end = max(speech_end, (item["offset"] + item["duration"]) / TICKS_PER_SECOND)
        if words and output_path.stat().st_size > 0:
            return group_word_boundaries(words), speech_end, words
    except Exception:
        # Fall back to local synthesis
        pass

    captions, dur = _fallback_synthesize_local(text, output_path)
    return captions, dur, []


async def prepare_narrated_spec(spec_path: Path, output_spec_path: Path, voice: str,
                                max_words: int = 5, overwrite_captions: bool = True,
                                rate: Optional[str] = "-8%") -> Path:
    """Create audio assets and a derived spec; never overwrite the approved source spec."""
    spec_path = spec_path.resolve()
    output_spec_path = output_spec_path.resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    scenes = spec.get("scenes", [])
    output_spec_path.parent.mkdir(parents=True, exist_ok=True)
    asset_dir = output_spec_path.parent / f"{output_spec_path.stem}_audio"
    tracks: List[Dict[str, Any]] = []
    timeline_cursor = 0.0

    # Group consecutive scenes that share a parent continuous narration
    scene_groups: List[List[Dict[str, Any]]] = []
    current_group: List[Dict[str, Any]] = []
    current_key = None

    for scene in scenes:
        parent_script = scene.get("parent_narration")
        scene_id = scene.get("scene_id")
        key = (scene_id, parent_script) if parent_script and scene_id else None
        if key is not None and key == current_key:
            current_group.append(scene)
        else:
            if current_group:
                scene_groups.append(current_group)
            current_group = [scene]
            current_key = key
    if current_group:
        scene_groups.append(current_group)

    track_index = 0
    for group in scene_groups:
        if len(group) > 1 and group[0].get("parent_narration"):
            parent_script = group[0]["parent_narration"].strip()
            group_duration = sum(float(s["duration"]) for s in group)
            track_index += 1
            audio_path = asset_dir / f"scene_{track_index:03d}.mp3"
            captions, speech_end, words = await synthesize_scene_words(parent_script, voice, audio_path, rate=rate)
            if speech_end > group_duration:
                audio_path.unlink(missing_ok=True)
                raise ValueError(
                    f"Narrative scene narration lasts {speech_end:.2f}s but total beat duration is "
                    f"{group_duration:.2f}s. Revise script or approve longer beats."
                )
            tracks.append({
                "source": (Path(f"{output_spec_path.stem}_audio") / audio_path.name).as_posix(),
                "start": round(timeline_cursor, 3),
                "gain": 1.0,
                "duration": round(speech_end, 3),
            })

            beat_cursor = 0.0
            word_cursor = 0
            for beat in group:
                b_dur = float(beat["duration"])
                b_script = beat.get("narration", "").strip()
                b_words = b_script.split()
                matched = []
                for _ in b_words:
                    if word_cursor < len(words):
                        matched.append(words[word_cursor])
                        word_cursor += 1

                if matched:
                    s_sec = matched[0]["offset"] / TICKS_PER_SECOND
                    e_sec = (matched[-1]["offset"] + matched[-1]["duration"]) / TICKS_PER_SECOND
                    rel_s = max(0.0, round(s_sec - beat_cursor, 3))
                    rel_e = min(b_dur, round(e_sec - beat_cursor, 3))
                    if rel_e > rel_s:
                        clean_text = " ".join(m["text"].strip() for m in matched)
                        for p in (",", ".", ";", ":", "!", "?"):
                            clean_text = clean_text.replace(" " + p, p)
                        beat["captions"] = [{"start": rel_s, "end": rel_e, "text": clean_text}]
                    else:
                        beat["captions"] = []
                else:
                    beat["captions"] = []
                beat_cursor += b_dur

            timeline_cursor += group_duration
        else:
            scene = group[0]
            script = scene.get("narration")
            scene_duration = float(scene["duration"])
            if not isinstance(script, str) or not script.strip():
                timeline_cursor += scene_duration
                continue
            if "captions" in scene and not overwrite_captions:
                raise ValueError(
                    f"Scene already has captions. Revise the source spec before generating aligned captions."
                )
            track_index += 1
            audio_path = asset_dir / f"scene_{track_index:03d}.mp3"
            captions, speech_end = await synthesize_scene(script.strip(), voice, audio_path, rate=rate)
            if speech_end > scene_duration:
                audio_path.unlink(missing_ok=True)
                raise ValueError(
                    f"Scene narration lasts {speech_end:.2f}s but its approved duration is "
                    f"{scene_duration:.2f}s. Revise the script or approve a longer scene, then rerun."
                )
            for caption in captions:
                caption["start"] = min(caption["start"], max(0.0, scene_duration - 0.001))
                caption["end"] = min(caption["end"], scene_duration)
                if caption["end"] <= caption["start"]:
                    raise ValueError(f"Scene has a caption too short for millisecond timing.")
            scene["captions"] = captions
            tracks.append({
                "source": (Path(f"{output_spec_path.stem}_audio") / audio_path.name).as_posix(),
                "start": round(timeline_cursor, 3),
                "gain": 1.0,
                "duration": round(speech_end, 3),
            })
            timeline_cursor += scene_duration

    if not tracks:
        raise ValueError("No scene contains a non-empty 'narration' script")
    audio_cfg = spec.setdefault("audio", {})
    if not isinstance(audio_cfg, dict):
        raise ValueError("Top-level 'audio' must be an object")
    existing_tracks = audio_cfg.get("tracks", [])
    if existing_tracks and not overwrite_captions:
        raise ValueError("Source spec already has audio tracks. Combine tracks intentionally rather than replacing them.")
    audio_cfg["tracks"] = tracks
    output_spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + chr(10), encoding="utf-8")
    return output_spec_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate narration and word-aligned captions from a content spec.")
    parser.add_argument("spec", type=Path, help="Approved source content spec JSON")
    parser.add_argument("--voice", default="en-US-AriaNeural", help="Edge TTS voice name")
    parser.add_argument("--output", type=Path, help="Derived spec path (source spec is never overwritten)")
    parser.add_argument("--max-words", type=int, default=5, help="Maximum words per caption chunk")
    args = parser.parse_args()
    output = args.output or args.spec.with_name(f"{args.spec.stem}.narrated.json")
    try:
        result = asyncio.run(prepare_narrated_spec(args.spec, output, args.voice, args.max_words))
    except (ValueError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    print(f"Generated narration spec: {result}")
    print("Inspect generated voice and captions, then render the derived spec for review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
