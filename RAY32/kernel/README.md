# RAY32 SDK

Copy **ray32.inc** and the **ray32/** directory next to your BASIC source. The optional **ray32_starter.bas** opens directly in Atari Dev Studio.

```basic
 includesfile ray32.inc
```

The manifest selects RAY32 through batari Basic's normal postprocessor. No compiler changes or IDE tasks. F5 compiles and launches the starter. Use bB 1.9 or a compatible release. Read the project's top-level README for API, custom assets and constraints.

The BASIC callback must yield with `goto R32Yield`. The SDK owns the F6 layout and 128-byte RAM ABI, so stock kernel-specific commands and directives do not apply. The reference example in `examples/cripta` contains a copy of the SDK for immediate compilation.
