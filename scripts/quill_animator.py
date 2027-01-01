"""Cinematic Peacock Feather Quill Writing Animator & Frame Compositor."""

from __future__ import annotations

import math
import random
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

WIDTH, HEIGHT = 1080, 1920
FPS = 30
SCENE_W, SCENE_H = 920, 490
SCENE_X, SCENE_Y = (WIDTH - SCENE_W) // 2, 315


def compute_speech_envelope(
    voice_wav_path: Path,
    total_frames: int,
    fps: int = FPS,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Analyze voice-only WAV to detect active speech vs pauses at frame resolution.
    Returns:
      - speech_gate: bool[total_frames] (True while speaking, False during pauses >= 0.17s)
      - quill_vis: float32[total_frames] in [0.0, 1.0] with smooth entrance/exit easing
    """
    with wave.open(str(voice_wav_path), "rb") as wf:
        n_ch = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())

    if sampwidth == 2:
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    else:
        samples = np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0
    if n_ch > 1:
        samples = samples.reshape(-1, n_ch).mean(axis=1)

    spf = max(1, int(round(sr / fps)))
    rms = np.zeros(total_frames, dtype=np.float32)
    for f in range(total_frames):
        s0 = f * spf
        s1 = min(len(samples), s0 + spf)
        if s1 > s0:
            chunk = samples[s0:s1]
            rms[f] = float(np.sqrt(np.mean(chunk * chunk)))

    peak = float(np.percentile(rms, 98)) if total_frames > 0 else 0.0
    thresh = max(120.0, peak * 0.045)
    raw_active = rms > thresh

    # Bridge brief inter-syllable dips < 5 frames (~0.17s); treat >= 5 frames as real pause
    speech_gate = raw_active.copy()
    n = len(speech_gate)
    i = 0
    while i < n:
        if not speech_gate[i]:
            j = i
            while j < n and not speech_gate[j]:
                j += 1
            if i > 0 and j < n and (j - i) < 5:
                speech_gate[i:j] = True
            i = j
        else:
            i += 1

    # Smooth entrance (5 frames ~0.17s) and smooth exit (7 frames ~0.23s)
    quill_vis = np.zeros(total_frames, dtype=np.float32)
    vis = 0.0
    enter_step = 1.0 / 5.0
    exit_step = 1.0 / 7.0
    for f in range(total_frames):
        if speech_gate[f]:
            vis = min(1.0, vis + enter_step)
        else:
            vis = max(0.0, vis - exit_step)
        quill_vis[f] = vis

    return speech_gate, quill_vis


@dataclass
class QuillStage:
    name: str
    duration: float
    bg_rgba: Image.Image      # 1080x1920 static card/frame/overlay (with black veil)
    text_rgba: Image.Image    # 1080x1920 transparent layer of shaped text to write
    lines: list[tuple[int, int, int, int]]  # (y0, y1, x0, x1) per text line
    show_scene: bool = True


def build_peacock_quill_sprite() -> tuple[Image.Image, tuple[int, int]]:
    """
    Create a high-detail procedural Peacock Feather Quill Pen RGBA sprite
    (ornate carved gold holder, engraved calligraphy nib, natural curved barbs,
    and multi-ringed iridescent Morpankh eye).
    Returns (sprite_image, (tip_x, tip_y)) where (tip_x, tip_y) is the nib point.
    """
    size = 420
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    # Nib tip at bottom-left, extending up-right at a graceful calligraphy slant
    tip = (28, 392)
    nib_base = (62, 356)
    holder_top = (128, 286)
    feather_end = (352, 48)

    def _shaft_pt(t: float) -> tuple[float, float]:
        # Gentle organic S-curve along the feather shaft
        bx = holder_top[0] + (feather_end[0] - holder_top[0]) * t
        by = holder_top[1] + (feather_end[1] - holder_top[1]) * t
        curve = -12.0 * math.sin(t * math.pi)
        return bx + curve, by + curve * 0.4

    # 1. Soft lower olive-bronze & upper emerald-gold feather barbs
    rng = random.Random(108)
    for i in range(110):
        t = 0.04 + (i / 109.0) * 0.94
        sx, sy = _shaft_pt(t)
        envelope = math.sin(min(1.0, t * 1.05) * math.pi)
        barb_len = 22 + 68 * envelope + rng.uniform(-5, 6)
        ang_l = math.radians(-128 + 18 * t + rng.uniform(-4, 4))
        ang_r = math.radians(32 - 14 * t + rng.uniform(-4, 4))
        if t < 0.56:
            c_l = (96, 82, 54, 185) if i % 2 == 0 else (74, 62, 40, 170)
            c_r = (112, 94, 62, 180)
        else:
            c_l = (24, 138, 96, 195) if i % 2 == 0 else (34, 112, 128, 185)
            c_r = (196, 148, 48, 185) if i % 3 == 0 else (28, 148, 102, 190)

        for ang, col in ((ang_l, c_l), (ang_r, c_r)):
            ex = sx + barb_len * math.cos(ang)
            ey = sy + barb_len * math.sin(ang)
            mx = (sx + ex) * 0.5 + 5 * math.sin(t * 6.0)
            my = (sy + ey) * 0.5 - 4
            draw.line([(sx, sy), (mx, my), (ex, ey)], fill=col, width=2)

    # 2. Multi-ringed iridescent Peacock Eye (Morpankh)
    eye_cx, eye_cy = _shaft_pt(0.76)
    eye_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ed = ImageDraw.Draw(eye_layer, "RGBA")
    cx, cy = 120, 120
    ed.ellipse([cx - 54, cy - 42, cx + 54, cy + 42], fill=(42, 148, 92, 215))
    ed.ellipse([cx - 46, cy - 35, cx + 46, cy + 35], fill=(168, 118, 52, 230))
    ed.ellipse([cx - 36, cy - 27, cx + 36, cy + 27], fill=(214, 168, 72, 238))
    ed.ellipse([cx - 27, cy - 21, cx + 27, cy + 21], fill=(16, 162, 148, 245))
    ed.ellipse([cx - 19, cy - 15, cx + 19, cy + 15], fill=(14, 78, 178, 250))
    ed.ellipse([cx - 11, cy - 9, cx + 11, cy + 9], fill=(12, 22, 68, 255))
    # Subtle heart-notch at bottom of dark core + specular highlight
    ed.ellipse([cx - 5, cy + 3, cx + 5, cy + 11], fill=(16, 162, 148, 235))
    ed.ellipse([cx - 6, cy - 7, cx + 1, cy - 1], fill=(255, 248, 225, 195))
    rot_eye = eye_layer.crop((cx - 60, cy - 48, cx + 60, cy + 48)).rotate(42, resample=Image.Resampling.BICUBIC, expand=True)
    img.alpha_composite(rot_eye, (int(eye_cx - rot_eye.width // 2), int(eye_cy - rot_eye.height // 2)))

    # 3. Natural ivory/cream curved rachis (shaft)
    shaft_pts = [_shaft_pt(k / 30.0) for k in range(31)]
    draw.line(shaft_pts, fill=(238, 224, 192, 255), width=5)
    draw.line(shaft_pts, fill=(196, 170, 122, 180), width=2)

    # 4. Ornate antique-gold pen holder with filigree rings
    draw.line([nib_base, holder_top], fill=(138, 96, 22, 255), width=15)
    draw.line([nib_base, holder_top], fill=(214, 168, 64, 255), width=10)
    draw.line([nib_base, holder_top], fill=(250, 224, 138, 235), width=4)
    for rt in (0.08, 0.28, 0.50, 0.72, 0.94):
        rx = nib_base[0] + (holder_top[0] - nib_base[0]) * rt
        ry = nib_base[1] + (holder_top[1] - nib_base[1]) * rt
        r = 9 if rt in (0.08, 0.94) else 7
        draw.ellipse([rx - r, ry - r, rx + r, ry + r], fill=(236, 192, 86, 255), outline=(104, 68, 14, 255), width=2)

    # 5. Engraved golden calligraphy nib with breather hole & ink slit
    draw.polygon(
        [
            tip,
            (nib_base[0] - 9, nib_base[1] - 4),
            (nib_base[0] - 3, nib_base[1] - 11),
            (nib_base[0] + 11, nib_base[1] + 3),
            (nib_base[0] + 4, nib_base[1] + 9),
        ],
        fill=(228, 186, 82, 255),
        outline=(98, 64, 12, 255),
    )
    mid_nib = ((tip[0] + nib_base[0]) // 2, (tip[1] + nib_base[1]) // 2)
    draw.line([tip, mid_nib], fill=(72, 46, 8, 240), width=2)
    draw.ellipse([mid_nib[0] - 3, mid_nib[1] - 3, mid_nib[0] + 3, mid_nib[1] + 3], fill=(48, 30, 6, 255))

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
    parallax_bg_rgb: np.ndarray | None,
    write_p: float,
    quill_vis: float,
    t_sec: float,
    quill_arr: np.ndarray,
    quill_tip: tuple[int, int],
    glow_arr: np.ndarray,
    particles: list[tuple[float, float, float, float, int]],
    progress_rgb: tuple[int, int, int],
    total_progress: float,
) -> np.ndarray:
    """Render one RGB24 frame with 4-layer 3D parallax depth, shaped text, particles, and progress bar."""
    bg_arr = np.asarray(stage.bg_rgba, dtype=np.float32)

    if parallax_bg_rgb is not None:
        # Layer 1 (Far 0.3x): slow-drifting 9:16 theme background
        rgb = parallax_bg_rgb.astype(np.float32)
        # Layer 2: continuous dark overlay + foreground chrome (badge, card, borders)
        ov_alpha = bg_arr[:, :, 3:4] / 255.0
        rgb = rgb * (1.0 - ov_alpha) + bg_arr[:, :, :3] * ov_alpha
    else:
        rgb = bg_arr[:, :, :3].copy()

    # Layer 3 (Midground 1.0x): animated Ken Burns scene inside cutout
    if stage.show_scene:
        cut_alpha = bg_arr[SCENE_Y:SCENE_Y + SCENE_H, SCENE_X:SCENE_X + SCENE_W, 3:4] / 255.0
        scene_mix = rgb[SCENE_Y:SCENE_Y + SCENE_H, SCENE_X:SCENE_X + SCENE_W] * cut_alpha + scene_rgb.astype(np.float32) * (1.0 - cut_alpha)
        rgb[SCENE_Y:SCENE_Y + SCENE_H, SCENE_X:SCENE_X + SCENE_W] = scene_mix

    # Layer 4 (Atmosphere 1.6x): subtle floating golden dust particles
    for px0, py0, spd_x, spd_y, rad in particles:
        px = int((px0 + t_sec * spd_x * 1.6 + 24.0 * math.sin(t_sec * 0.9 + py0 * 0.01)) % WIDTH)
        py = int((py0 - t_sec * spd_y * 1.6) % HEIGHT)
        x_a, x_b = max(0, px - rad), min(WIDTH, px + rad + 1)
        y_a, y_b = max(0, py - rad), min(HEIGHT, py + rad + 1)
        if x_b > x_a and y_b > y_a:
            rgb[y_a:y_b, x_a:x_b] = np.clip(
                rgb[y_a:y_b, x_a:x_b] * 0.70 + np.array([245.0, 205.0, 110.0], dtype=np.float32) * 0.30,
                0,
                255,
            )

    # Layer 5 (Foreground 0.0x locked): crisp shaped text
    text_arr = np.asarray(stage.text_rgba, dtype=np.float32)
    t_alpha = text_arr[:, :, 3:4] / 255.0
    rgb = rgb * (1.0 - t_alpha) + text_arr[:, :, :3] * t_alpha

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
    voice_audio_path: Path | None = None,
    parallax_bg_path: Path | None = None,
) -> Path:
    """Stream animated 30fps RGB24 frames to FFmpeg with 4-layer 3D parallax & crossfades."""
    quill_img, quill_tip = build_peacock_quill_sprite()
    quill_arr = np.asarray(quill_img, dtype=np.float32)
    glow_arr = np.asarray(build_glow_sprite(), dtype=np.float32)

    # Pre-scale scene image for smooth Ken Burns zoom/pan
    scene_src = Image.open(scene_path).convert("RGB").resize((1200, 640), Image.Resampling.LANCZOS)
    scene_np = np.asarray(scene_src, dtype=np.uint8)

    # Pre-scale 9:16 background for subtle 0.3x far-layer 3D parallax
    parallax_np = None
    if parallax_bg_path and parallax_bg_path.exists():
        p_src = Image.open(parallax_bg_path).convert("RGB").resize((1160, 2060), Image.Resampling.LANCZOS)
        parallax_np = np.asarray(p_src, dtype=np.uint8)

    rng = random.Random(108)
    particles = [
        (rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT), rng.uniform(-6, 6), rng.uniform(14, 34), rng.choice((2, 2, 3)))
        for _ in range(28)
    ]

    stage_frame_counts = [max(1, int(round(s.duration * FPS))) for s in stages]
    total_frames = sum(stage_frame_counts)
    total_dur = total_frames / float(FPS)
    fade_frames = int(0.30 * FPS)

    env_path = voice_audio_path if (voice_audio_path and voice_audio_path.exists()) else audio_path
    speech_gate, quill_vis_arr = compute_speech_envelope(env_path, total_frames, FPS)

    cmd = [
        ffmpeg_bin, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS),
        "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-t", f"{total_dur:.3f}",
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

    def get_parallax_crop(frame_idx: int) -> np.ndarray | None:
        if parallax_np is None:
            return None
        p = frame_idx / max(1, total_frames - 1)
        zoom = 1.0 + 0.045 * p
        cw = int(1160 / zoom)
        ch = int(2060 / zoom)
        # Counter-drift relative to midground scene for real 3D parallax depth
        if motion_mode == 1:
            x0 = int((1160 - cw) * (1.0 - p) * 0.5)
        elif motion_mode == 2:
            x0 = int((1160 - cw) * p * 0.5)
        else:
            x0 = (1160 - cw) // 2
        y0 = int((2060 - ch) * (0.3 + 0.4 * p))
        crop = Image.fromarray(parallax_np[y0:y0 + ch, x0:x0 + cw]).resize((WIDTH, HEIGHT), Image.Resampling.BILINEAR)
        return np.asarray(crop, dtype=np.uint8)

    frame_idx = 0
    prev_end_frame: np.ndarray | None = None

    for s_idx, (stage, n_frames) in enumerate(zip(stages, stage_frame_counts)):
        stage_gate = speech_gate[frame_idx:frame_idx + n_frames]
        total_active = max(1, int(np.sum(stage_gate)))
        active_so_far = 0

        for lf in range(n_frames):
            if stage_gate[lf]:
                active_so_far += 1
            write_p = min(1.0, (active_so_far / float(total_active)) * 1.18)
            q_vis = float(quill_vis_arr[frame_idx])
            t_sec = frame_idx / FPS
            scene_rgb = get_scene_crop(frame_idx)
            p_bg_rgb = get_parallax_crop(frame_idx)
            cur_rgb = _composite_quill_and_text(
                stage=stage,
                scene_rgb=scene_rgb,
                parallax_bg_rgb=p_bg_rgb,
                write_p=write_p,
                quill_vis=q_vis,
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
