import os

# Fastest Run-Length Encoder.
#
# Reads the single /input/<id>.in file (1..900000 lowercase letters plus a
# line end) and writes its run-length encoding to /output/<id>.out, e.g.
# aaabbc -> a3b2c1.  Ranking is CPU time among entries passing every hidden
# test, so the encoder picks one of three strategies from a 16 KiB sample.
# Every strategy is correct on every input; the sample only chooses speed:
#
#   segment  - long runs are sparse: interleave the whole line with "1"
#              counts using bytearray slice assignment (C speed), then
#              splice in the few long runs, whose positions come from a
#              big-integer XOR of the line with itself shifted by one
#              byte (a zero byte marks "same as next letter").
#   chunk    - two-letter alphabet, dense runs: cache the encoding of
#              each 8-byte chunk (at most 256 distinct) and merge the
#              boundary runs in a tight loop over 64-bit words.
#   loop     - everything else: a plain byte loop appending precomputed
#              letter+count pairs, which beats groupby/regex here.
#
# No re/glob imports (their import cost is charged to every run).

_CNT = [str(n).encode() for n in range(64)]
_PAIR = [[bytes([c]) + d for d in _CNT] for c in range(97, 123)]


def _pair(c, n):
    if n < 64:
        return _PAIR[c - 97][n]
    return bytes([c]) + str(n).encode()


def _loop(s):
    out = []
    ap = out.append
    pair = _PAIR
    prev = s[0]
    cnt = 1
    for c in s[1:]:
        if c == prev:
            cnt += 1
        else:
            ap(pair[prev - 97][cnt] if cnt < 64
               else bytes([prev]) + str(cnt).encode())
            prev = c
            cnt = 1
    ap(pair[prev - 97][cnt] if cnt < 64
       else bytes([prev]) + str(cnt).encode())
    return b"".join(out)


def _segment(s):
    n = len(s)
    x = int.from_bytes(s, "little")
    y = (x ^ (x >> 8)).to_bytes(n, "little")  # y[i] == 0 iff s[i] == s[i+1]
    z = y.translate(bytes([1] + [0] * 255))   # 1 inside a run, 0 at its end
    # Ones first, then overwrite the even slots with the letters: one
    # allocation less than building b"1" * n for the odd slots.
    inter = bytearray(b"1" * (2 * n))
    inter[0::2] = s
    parts = []
    ap = parts.append
    pos = 0
    i = y.find(b"\x00")
    while i != -1:
        b = z.find(b"\x00", i) + 1  # end of this long run
        if i > pos:
            ap(inter[2 * pos:2 * i])
        ap(_pair(s[i], b - i))
        pos = b
        i = y.find(b"\x00", pos)
    if pos < n:
        ap(inter[2 * pos:])
    return b"".join(parts)


def _chunk_info(bts):
    runs = []
    prev = bts[0]
    cnt = 1
    for c in bts[1:]:
        if c == prev:
            cnt += 1
        else:
            runs.append((prev, cnt))
            prev = c
            cnt = 1
    runs.append((prev, cnt))
    if len(runs) == 1:
        c, n = runs[0]
        return (c, n, b"", c, n)
    mid = b"".join(_PAIR[c - 97][n] for c, n in runs[1:-1])
    return (runs[0][0], runs[0][1], mid, runs[-1][0], runs[-1][1])


def _chunk(s):
    n = len(s)
    main = n // 8 * 8
    words = memoryview(s)[:main].cast("Q")
    cache = {}
    get = cache.get
    out = []
    ap = out.append
    pair = _PAIR
    pending_c = -1
    pending_n = 0
    for w in words:
        v = get(w)
        if v is None:
            v = _chunk_info(w.to_bytes(8, "little"))
            cache[w] = v
        fc, fn, mid, lc, ln = v
        if fc == pending_c:
            fn += pending_n
        elif pending_c != -1:
            ap(pair[pending_c - 97][pending_n] if pending_n < 64
               else bytes([pending_c]) + str(pending_n).encode())
        if mid or fc != lc:
            ap(pair[fc - 97][fn] if fn < 64
               else bytes([fc]) + str(fn).encode())
            if mid:
                ap(mid)
            pending_c, pending_n = lc, ln
        else:
            pending_c, pending_n = fc, fn
    tail = s[main:]
    if tail:
        fc, fn, mid, lc, ln = _chunk_info(tail)
        if fc == pending_c:
            fn += pending_n
        elif pending_c != -1:
            ap(pair[pending_c - 97][pending_n] if pending_n < 64
               else bytes([pending_c]) + str(pending_n).encode())
        if mid or fc != lc:
            ap(pair[fc - 97][fn] if fn < 64
               else bytes([fc]) + str(fn).encode())
            if mid:
                ap(mid)
            pending_c, pending_n = lc, ln
        else:
            pending_c, pending_n = fc, fn
    if pending_c != -1:
        ap(pair[pending_c - 97][pending_n] if pending_n < 64
           else bytes([pending_c]) + str(pending_n).encode())
    return b"".join(out)


def encode(s):
    n = len(s)
    if n < 4096:
        return _loop(s) if n else b""
    sample = s[:16384]
    alpha = set(sample)
    if len(alpha) == 1:
        if not s.strip(sample[:1]):
            return _pair(s[0], n)
        return _segment(s)
    m = len(sample)
    x = int.from_bytes(sample, "little")
    y = (x ^ (x >> 8)).to_bytes(m, "little")
    if y.count(b"\x00") * 8 < m:
        return _segment(s)
    if len(alpha) <= 2:
        return _chunk(s)
    return _loop(s)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
        if name is None:
            name = entry
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    s = data.rstrip(b"\r\n")
    out = encode(s) + b"\n"
    stem = name[:-3] if name.endswith(".in") else name
    fd = os.open(os.path.join(out_dir, stem + ".out"),
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        view = memoryview(out)
        while view:
            view = view[os.write(fd, view):]
    finally:
        os.close(fd)
    os._exit(0)


if __name__ == "__main__":
    main()
