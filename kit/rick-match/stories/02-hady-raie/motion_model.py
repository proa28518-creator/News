"""Pure motion/timing helpers shared by the Hady scene and Blender-free tests."""
from bisect import bisect_right
import math

FPS = 24
NF = 954


def frame_at(sec, fps=FPS):
    # Frame 1 is t=0; subsequent frames are (f-1)/fps. Ceil ensures a
    # storyboard in-point never cuts early because of round-to-nearest.
    return max(1, min(NF, int(math.ceil(sec * fps - 1e-9)) + 1))


def shot_index(frame, shot_times, fps=FPS):
    """Use the latest shot in-point reached; gaps retain the preceding setup."""
    sec = (frame - 1) / float(fps)
    starts = [s for s, _ in shot_times]
    return max(0, min(len(starts) - 1, bisect_right(starts, sec) - 1))


def hermite_value(frame, key_frames, values):
    """C1 cubic Hermite through timed scalar keys with shared knot tangents."""
    if frame <= key_frames[0]:
        return float(values[0])
    if frame >= key_frames[-1]:
        return float(values[-1])
    i = bisect_right(key_frames, frame) - 1
    t0, t1 = key_frames[i], key_frames[i + 1]
    dt = float(t1 - t0)
    u = (frame - t0) / dt
    secants = [(values[j + 1] - values[j]) / float(key_frames[j + 1] - key_frames[j])
               for j in range(len(key_frames) - 1)]
    m0 = secants[0] if i == 0 else (secants[i - 1] + secants[i]) * 0.5
    m1 = secants[-1] if i + 1 == len(key_frames) - 1 else (secants[i] + secants[i + 1]) * 0.5
    h00 = 2*u**3 - 3*u**2 + 1
    h10 = u**3 - 2*u**2 + u
    h01 = -2*u**3 + 3*u**2
    h11 = u**3 - u**2
    return h00*values[i] + h10*dt*m0 + h01*values[i+1] + h11*dt*m1


def smoothstep(u):
    u = max(0.0, min(1.0, float(u)))
    return u*u*(3.0 - 2.0*u)
