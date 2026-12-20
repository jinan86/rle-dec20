# Fastest Run-Length Encoder

![make.fun competition](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)
![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/jinan86/rle-dec20/rank.svg)
![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/jinan86/rle-dec20/reward.svg)

Entry for the make.fun competition
[Fastest Run-Length Encoder](https://make.fun/c/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58):
read one line of 1 to 900,000 lowercase letters from `/input/<id>.in`
and write its run-length encoding (`aaabbc` -> `a3b2c1`) to
`/output/<id>.out`. Among entries passing every hidden test, the least
CPU time wins.

`main.py` (Python 3.13, standard library only) samples the first
16 KiB and picks one of three encoders, each correct on every input:

- **segment** — long runs are sparse: interleave the line with `1`
  counts via bytearray slice assignment, then splice in the few long
  runs located with a big-integer XOR boundary mask.
- **chunk** — two-letter alphabet with dense runs: cache each 8-byte
  chunk's encoding and merge boundary runs over 64-bit words.
- **loop** — otherwise: a plain byte loop appending precomputed
  letter+count pairs.

It honours `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` (defaults
`/input` and `/output`), strips any line end, and writes the encoding
plus a newline. The output is byte-identical on every run.

## Run

```sh
python3 -P -s main.py
cat /output/<id>.out
```

## License

MIT, see [LICENSE](LICENSE).
