"""Cinematic Peacock Feather Quill Writing Animator & Frame Compositor."""

from __future__ import annotations

import math
import random
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

WIDTH, HEIGHT = 1080, 1920
FPS = 30
SCENE_W, SCENE_H = 920, 490
SCENE_X, SCENE_Y = (WIDTH - SCENE_W) // 2, 315


@dataclass
class QuillStage:
    name: str
    duration: float
    bg_rgba: Image.Image      # 1080x1920 static card/frame/overlay (with black veil)
    text_rgba: Image.Image    # 1080x1920 transparent layer of shaped text to write
    lines: list[tuple[int, int, int, int]]  # (y0, y1, x0, x1) per text line
    show_scene: bool = True


QUILL_ASSET = Path(__file__).resolve().parent.parent / "assets" / "branding" / "peacock_quill.png"


def build_peacock_quill_sprite() -> tuple[Image.Image, tuple[int, int]]:
    """
    Load the real Peacock Feather Quill Pen RGBA sprite (with procedural fallback).
    Returns (sprite_image, (tip_x, tip_y)) where (tip_x, tip_y) is the exact nib point.
    """
    if QUILL_ASSET.exists():
        img = Image.open(QUILL_ASSET).convert("RGBA")
        alpha = np.asarray(img)[:, :, 3]
        rows = np.where(np.any(alpha > 40, axis=1))[0]
        if len(rows) > 0:
            tip_y = int(rows[-1])
            cols = np.where(alpha[tip_y] > 40)[0]
            tip_x = int(np.mean(cols)) if len(cols) > 0 else img.width // 2
            return img, (tip_x, tip_y)

    size = 340
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    # Nib tip at bottom-left (22, 318), shaft extending up-right to (275, 55)
    tip = (22, 318)
    holder_base = (52, 286)
    holder_top = (106, 232)
    feather_end = (278, 52)

    # Iridescent feather barbs (peacock green/teal/gold)
    rng = random.Random(47)
    for i in range(65):
        t = 0.15 + (i / 64.0) * 0.85
        sx = holder_top[0] + (feather_end[0] - holder_top[0]) * t
        sy = holder_top[1] + (feather_end[1] - holder_top[1]) * t
        barb_len = 26 + 38 * math.sin(t * math.pi)
        ang_l = math.radians(-115 + rng.uniform(-6, 6))
        ang_r = math.radians(25 + rng.uniform(-6, 6))
        c_green = (24, 148, 112, 175) if i % 2 == 0 else (18, 118, 148, 165)
        c_gold = (212, 175, 55, 130)
        draw.line([(sx, sy), (sx + barb_len * math.cos(ang_l), sy + barb_len * math.sin(ang_l))], fill=c_green, width=2)
        draw.line([(sx, sy), (sx + barb_len * math.cos(ang_r), sy + barb_len * math.sin(ang_r))], fill=c_green, width=2)
        if i % 4 == 0:
            draw.line([(sx, sy), (sx + barb_len * 0.85 * math.cos(ang_l), sy + barb_len * 0.85 * math.sin(ang_l))], fill=c_gold, width=1)

    # Peacock eye (Morpankh) near the upper feather
    eye_cx, eye_cy = 248, 82
    draw.ellipse([eye_cx - 42, eye_cy - 32, eye_cx + 42, eye_cy + 32], fill=(204, 152, 44, 230))
    draw.ellipse([eye_cx - 32, eye_cy - 24, eye_cx + 32, eye_cy + 24], fill=(20, 140, 110, 240))
    draw.ellipse([eye_cx - 21, eye_cy - 16, eye_cx + 21, eye_cy + 16], fill=(14, 72, 158, 245))
    draw.ellipse([eye_cx - 11, eye_cy - 9, eye_cx + 11, eye_cy + 9], fill=(10, 18, 48, 255))
    draw.ellipse([eye_cx - 5, eye_cy - 5, eye_cx + 1, eye_cy + 1], fill=(255, 245, 210, 210))

    # Cream/gold feather rachis (shaft)
    draw.line([holder_top, feather_end], fill=(246, 232, 196, 255), width=5)
    draw.line([holder_top, feather_end], fill=(212, 175, 55, 190), width=2)

    # Traditional golden pen holder
    draw.line([holder_base, holder_top], fill=(184, 134, 34, 255), width=12)
    draw.line([holder_base, holder_top], fill=(245, 208, 108, 255), width=6)
    # Decorative rings on holder
    for rt in (0.15, 0.5, 0.85):
        rx = holder_base[0] + (holder_top[0] - holder_base[0]) * rt
        ry = holder_base[1] + (holder_top[1] - holder_base[1]) * rt
        draw.ellipse([rx - 7, ry - 7, rx + 7, ry + 7], fill=(255, 224, 130, 255), outline=(140, 92, 16, 255), width=2)

    # Pointed calligraphy nib
    draw.polygon(
        [tip, (holder_base[0] - 5, holder_base[1] - 5), (holder_base[0] + 5, holder_base[1] + 5)],
        fill=(238, 198, 92, 255),
        outline=(120, 76, 14, 255),
    )
    draw.line([tip, holder_base], fill=(120, 76, 14, 220), width=2)

    return img, tip


def build_glow_sprite() -> Image.Image:
    """Warm golden ink-flow radial glow centered at (48, 48)."""
    g = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    d = ImageDraw.Draw(g, "RGBA")
    d.ellipse([24, 24, 72, 72], fill=(255, 210, 105, 150))
    d.ellipse([36, 36, 60, 60], fill=(255, 242, 190, 210))
    return g.filter(ImageFilter.GaussianBlur(radius=14))


def detect_text_lines(text_rgba: Image.Image, y_min: int, y_max: int) -> list[tuple[int, int, int, int]]:
    """Detect exact (y0, y1, x0, x1) bounding boxes for every non-empty text line."""
    alpha = np.asarray(text_rgba)[:, :, 3]
    band = alpha[y_min:y_max, :]
    row_has = np.any(band > 16, axis=1)

    lines: list[tuple[int, int, int, int]] = []
    in_line = False
    start_r = 0
    for r, flag in enumerate(row_has):
        if flag and not in_line:
            in_line = True
            start_r = r
        elif not flag and in_line:
            in_line = False
            if r - start_r >= 8:
                sub = band[start_r:r, :]
                cols = np.where(np.any(sub > 16, axis=0))[0]
                if len(cols) > 0:
                    lines.append((y_min + start_r, y_min + r, int(cols[0]), int(cols[-1])))
    if in_line and len(row_has) - start_r >= 8:
        sub = band[start_r:, :]
        cols = np.where(np.any(sub > 16, axis=0))[0]
        if len(cols) > 0:
            lines.append((y_min + start_r, y_max, int(cols[0]), int(cols[-1])))

    # Merge tiny diacritic/matra rows that are within 4px of a main line
    merged: list[tuple[int, int, int, int]] = []
    for box in lines:
        if merged and box[0] - merged[-1][1] <= 4:
            py0, py1, px0, px1 = merged[-1]
            merged[-1] = (py0, box[1], min(px0, box[2]), max(px1, box[3]))
        else:
            merged.append(box)
    return merged


def _composite_quill_and_text(
    stage: QuillStage,
    scene_rgb: np.ndarray,
    progress: float,
    t_sec: float,
    quill_arr: np.ndarray,
    quill_tip: tuple[int, int],
    glow_arr: np.ndarray,
    particles: list[tuple[float, float, float, float, int]],
    progress_rgb: tuple[int, int, int],
    total_progress: float,
) -> np.ndarray:
    """Render one RGB24 frame for a given stage and writing progress [0..1]."""
    frame = np.array(stage.bg_rgba, dtype=np.uint8)

    # Insert animated scene inside cutout when visible
    if stage.show_scene:
        # bg_rgba has alpha=0 inside cutout
        cut_alpha = frame[SCENE_Y:SCENE_Y + SCENE_H, SCENE_X:SCENE_X + SCENE_W, 3:4].astype(np.float32) / 255.0
        bg_slice = frame[SCENE_Y:SCENE_Y + SCENE_H, SCENE_X:SCENE_X + SCENE_W, :3].astype(np.float32)
        blended = bg_slice * cut_alpha + scene_rgb.astype(np.float32) * (1.0 - cut_alpha)
        frame[SCENE_Y:SCENE_Y + SCENE_H, SCENE_X:SCENE_X + SCENE_W, :3] = blended.astype(np.uint8)

    rgb = frame[:, :, :3].astype(np.float32)

    # Progressive feathered ink reveal + synchronized quill tip
    text_arr = np.asarray(stage.text_rgba, dtype=np.float32)
    lines = stage.lines
    write_p = min(1.0, max(0.0, progress / 0.80))  # 80% writing, 20% readable hold

    tip_x, tip_y = None, None
    if lines:
        lengths = [max(20, x1 - x0) for (_, _, x0, x1) in lines]
        total_len = float(sum(lengths))
        target_len = write_p * total_len

        mask = np.zeros((HEIGHT, WIDTH), dtype=np.float32)
        acc = 0.0
        for idx, (y0, y1, x0, x1) in enumerate(lines):
            ln = float(lengths[idx])
            y_pad_top = max(0, y0 - 12)
            y_pad_bot = min(HEIGHT, y1 + 12)
            if target_len >= acc + ln:
                mask[y_pad_top:y_pad_bot, max(0, x0 - 12):min(WIDTH, x1 + 16)] = 1.0
            elif target_len > acc:
                frac = (target_len - acc) / ln
                cur_x = int(x0 + frac * ln)
                if cur_x > x0:
                    mask[y_pad_top:y_pad_bot, max(0, x0 - 12):cur_x] = 1.0
                # Soft 28px feather edge for smooth ink flow
                f_end = min(WIDTH, cur_x + 28)
                if f_end > cur_x:
                    ramp = np.linspace(1.0, 0.0, f_end - cur_x, dtype=np.float32)[None, :]
                    mask[y_pad_top:y_pad_bot, cur_x:f_end] = np.maximum(
                        mask[y_pad_top:y_pad_bot, cur_x:f_end], ramp
                    )
                tip_x = cur_x
                tip_y = int((y0 + y1) * 0.52 + 2.5 * math.sin(t_sec * 16.0))
                break
            acc += ln

        if write_p >= 1.0:
            # Reveal everything cleanly during hold; keep pen resting gracefully at end
            mask[:, :] = 1.0
            ly0, ly1, lx0, lx1 = lines[-1]
            tip_x = min(WIDTH - 40, lx1 + 14)
            tip_y = int((ly0 + ly1) * 0.52 + 1.5 * math.sin(t_sec * 3.0))

        t_alpha = (text_arr[:, :, 3:4] / 255.0) * mask[:, :, None]
        rgb = rgb * (1.0 - t_alpha) + text_arr[:, :, :3] * t_alpha

    # Subtle floating golden dust particles
    for px0, py0, spd_x, spd_y, rad in particles:
        px = int((px0 + t_sec * spd_x + 18.0 * math.sin(t_sec * 0.9 + py0 * 0.01)) % WIDTH)
        py = int((py0 - t_sec * spd_y) % HEIGHT)
        x_a, x_b = max(0, px - rad), min(WIDTH, px + rad + 1)
        y_a, y_b = max(0, py - rad), min(HEIGHT, py + rad + 1)
        if x_b > x_a and y_b > y_a:
            rgb[y_a:y_b, x_a:x_b] = np.clip(
                rgb[y_a:y_b, x_a:x_b] * 0.72 + np.array([245.0, 205.0, 110.0], dtype=np.float32) * 0.28,
                0,
                255,
            )

    # Golden ink-flow glow + Peacock Feather Quill Pen at tip
    if tip_x is not None and tip_y is not None:
        # Radial glow
        gh, gw = glow_arr.shape[:2]
        gx0, gy0 = tip_x - gw // 2, tip_y - gh // 2
        sx0, sy0 = max(0, gx0), max(0, gy0)
        sx1, sy1 = min(WIDTH, gx0 + gw), min(HEIGHT, gy0 + gh)
        if sx1 > sx0 and sy1 > sy0:
            gs = glow_arr[sy0 - gy0:sy1 - gy0, sx0 - gx0:sx1 - gx0]
            ga = (gs[:, :, 3:4] / 255.0) * (0.85 if write_p < 1.0 else 0.40)
            rgb[sy0:sy1, sx0:sx1] = rgb[sy0:sy1, sx0:sx1] * (1.0 - ga) + gs[:, :, :3] * ga

        # Quill sprite
        qh, qw = quill_arr.shape[:2]
        qx0, qy0 = tip_x - quill_tip[0], tip_y - quill_tip[1]
        dx0, dy0 = max(0, qx0), max(0, qy0)
        dx1, dy1 = min(WIDTH, qx0 + qw), min(HEIGHT, qy0 + qh)
        if dx1 > dx0 and dy1 > dy0:
            qs = quill_arr[dy0 - qy0:dy1 - qy0, dx0 - qx0:dx1 - qx0]
            qa = qs[:, :, 3:4] / 255.0
            rgb[dy0:dy1, dx0:dx1] = rgb[dy0:dy1, dx0:dx1] * (1.0 - qa) + qs[:, :, :3] * qa

    # Thin golden progress bar at bottom
    bar_w = int(870 * min(1.0, max(0.0, total_progress)))
    if bar_w > 0:
        rgb[1510:1516, 105:105 + bar_w] = np.array(progress_rgb, dtype=np.float32)

    return np.clip(rgb, 0, 255).astype(np.uint8)


def render_quill_video(
    stages: list[QuillStage],
    scene_path: Path,
    audio_path: Path,
    out_mp4: Path,
    ffmpeg_bin: str,
    progress_rgb: tuple[int, int, int],
    motion_mode: int = 0,
) -> Path:
    """Stream animated 30fps RGB24 frames to FFmpeg with smooth stage crossfades."""
    quill_img, quill_tip = build_peacock_quill_sprite()
    quill_arr = np.asarray(quill_img, dtype=np.float32)
    glow_arr = np.asarray(build_glow_sprite(), dtype=np.float32)

    # Pre-scale scene image for smooth Ken Burns zoom/pan
    scene_src = Image.open(scene_path).convert("RGB").resize((1200, 640), Image.Resampling.LANCZOS)
    scene_np = np.asarray(scene_src, dtype=np.uint8)

    rng = random.Random(108)
    particles = [
        (rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT), rng.uniform(-6, 6), rng.uniform(14, 34), rng.choice((2, 2, 3)))
        for _ in range(28)
    ]

    total_dur = sum(s.duration for s in stages)
    total_frames = max(1, int(round(total_dur * FPS)))
    fade_frames = int(0.35 * FPS)

    cmd = [
        ffmpeg_bin, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
        "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-t", f"{total_dur:.2f}",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    def get_scene_crop(frame_idx: int) -> np.ndarray:
        p = frame_idx / max(1, total_frames - 1)
        zoom = 1.0 + 0.08 * p
        cw = int(1200 / zoom)
        ch = int(640 / zoom)
        if motion_mode == 1:
            x0 = int((1200 - cw) * p)
        elif motion_mode == 2:
            x0 = int((1200 - cw) * (1.0 - p))
        else:
            x0 = (1200 - cw) // 2
        y0 = (640 - ch) // 2
        crop = Image.fromarray(scene_np[y0:y0 + ch, x0:x0 + cw]).resize((SCENE_W, SCENE_H), Image.Resampling.BILINEAR)
        return np.asarray(crop, dtype=np.uint8)

    frame_idx = 0
    prev_end_frame: np.ndarray | None = None

    for s_idx, stage in enumerate(stages):
        n_frames = max(1, int(round(stage.duration * FPS)))
        for lf in range(n_frames):
            t_sec = frame_idx / FPS
            scene_rgb = get_scene_crop(frame_idx)
            cur_rgb = _composite_quill_and_text(
                stage=stage,
                scene_rgb=scene_rgb,
                progress=lf / max(1, n_frames - 1),
                t_sec=t_sec,
                quill_arr=quill_arr,
                quill_tip=quill_tip,
                glow_arr=glow_arr,
                particles=particles,
                progress_rgb=progress_rgb,
                total_progress=frame_idx / max(1, total_frames - 1),
            )
            if s_idx > 0 and prev_end_frame is not None and lf < fade_frames:
                alpha = lf / float(fade_frames)
                out_rgb = (prev_end_frame.astype(np.float32) * (1.0 - alpha) + cur_rgb.astype(np.float32) * alpha).astype(np.uint8)
            else:
                out_rgb = cur_rgb
            proc.stdin.write(out_rgb.tobytes())
            if lf == n_frames - 1:
                prev_end_frame = cur_rgb
            frame_idx += 1

    proc.stdin.close()
    stderr_bytes = proc.stderr.read() if proc.stderr else b""
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg failed ({ret}): {stderr_bytes.decode('utf-8', errors='replace')[-800:]}")
    return out_mp4
