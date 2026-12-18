# RAY32 SDK

Copy **ray32.inc** and **ray32.asm** next to your BASIC source (two files; ray32.asm is the whole kernel). The optional **ray32_starter.bas** opens directly in Atari Dev Studio.

```basic
 includesfile ray32.inc
```

The manifest selects RAY32 through batari Basic's normal postprocessor. No compiler changes or IDE tasks. F5 compiles and launches the starter. Use bB 1.9 or a compatible release. Read the project's top-level README for API, custom assets and constraints.

The BASIC callback must yield with `goto R32Yield`. The SDK owns the F6 layout and 128-byte RAM ABI, so stock kernel-specific commands and directives do not apply. The reference example in `examples/cripta` contains a copy of the SDK for immediate compilation.

## If something fails

- `Source is not resolvable` / unknown symbols: `ray32.inc` and `ray32.asm` must sit in the same folder as the `.bas` you compile (the build log should say `User-defined ray32.inc found`).
- `RAY32 ERROR: your BASIC code is too big`: simplify the game logic; a good build prints how many bytes are still free.
- Freeze or reset: the callback must finish with `goto R32Yield` (not `gosub`).
- `set romsize`, `drawscreen`, `playfield` and `score` are not used with RAY32.
- `Bad substitution` printed by the Atari Dev Studio script is harmless.
