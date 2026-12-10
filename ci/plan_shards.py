#!/usr/bin/env python3
"""Split a frame list across N runners (contiguous chunks) and emit a GitHub Actions matrix.

  python3 ci/plan_shards.py --frames 1-228 --shards 20
  -> matrix={"include":[{"shard":1,"frames":"1-12"},...]}  total=228  first=1  last=228
Frame spec is the kit's own: "a-b,c,d-e".
"""
import argparse
import json
import os


def parse(spec):
    out = []
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return sorted(set(out))


def compress(frames):
    """[1,2,3,7,8] -> '1-3,7-8'"""
    runs, start, prev = [], None, None
    for f in frames:
        if start is None:
            start = prev = f
        elif f == prev + 1:
            prev = f
        else:
            runs.append((start, prev))
            start = prev = f
    if start is not None:
        runs.append((start, prev))
    return ",".join(f"{a}-{b}" if b > a else f"{a}" for a, b in runs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", required=True)
    ap.add_argument("--shards", type=int, default=20)
    a = ap.parse_args()
    frames = parse(a.frames)
    if not frames:
        raise SystemExit("no frames in spec %r" % a.frames)
    n = max(1, min(a.shards, 20, len(frames)))
    size, extra = divmod(len(frames), n)
    include, i = [], 0
    for s in range(n):
        k = size + (1 if s < extra else 0)
        chunk = frames[i:i + k]
        i += k
        include.append({"shard": s + 1, "frames": compress(chunk), "count": len(chunk)})
    matrix = {"include": include}
    res = {"matrix": json.dumps(matrix), "total": str(len(frames)), "first": str(frames[0]),
           "last": str(frames[-1]), "shards": str(n), "all": compress(frames)}
    for k, v in res.items():
        print(f"{k}={v}")
    gh = os.environ.get("GITHUB_OUTPUT")
    if gh:
        with open(gh, "a") as fh:
            for k, v in res.items():
                fh.write(f"{k}={v}\n")


if __name__ == "__main__":
    main()
