# Editing speed: Aorta and Helix 25.07.1

Local measurements on an Intel Core i7-12700H, Linux, Blood 0.0.19, GTK 3 and GtkSourceView 4. Aorta was built with `blood build --release --opt 3 -o ./aorta`. Helix was the installed `hx`, not a build from source.

## Median time (ms, lower is better)

| Workload | Aorta | Helix |
| --- | ---: | ---: |
| Launch to filename, SSD | 77.5 | 21.0 |
| 1 character + save, SSD | 6.049 | 3.850 |
| 16 characters + save, SSD | 7.399 | 6.056 |
| 64 characters + save, SSD | 14.571 | 20.221 |
| 1 character + save, tmpfs | 2.836 | 3.336 |
| 16 characters + save, tmpfs | 3.786 | 7.099 |
| 64 characters + save, tmpfs | 13.425 | 20.964 |

Aorta won the longer burst on both filesystems. Helix had the faster launch and shorter SSD edits. A single comparison run of Aorta before these changes (3493faa) took 130 ms to the filename and 167, 1,144 and 3,446 ms for the three SSD edit sizes. That baseline is indicative, not a five-run estimate.

## Method

- Use a temporary directory outside any Blood project. Start a fresh process on a 5,000-line `sample.blood`: `// benchmark`, `namespace demo`, `fn main() {`, 4,996 lines of `    let itemN = N // benchmark` for N from 0 through 4995, and `}`. Use LF after every line. Restore the fixture before each process.
- Drive Aorta through XTest in Xvfb (1100×780). Drive Helix through a 108×38 pseudo-terminal with xterm-256color, responding to its keyboard protocol probe. Do not count a terminal emulator launch. Observe the filename in the GTK window title or in Helix's first terminal output containing both the filename and the first comment. These are different startup milestones, not exact input-ready or screen-paint times.
- Move right twice to edit inside the comment. Wait 600 ms. Inject individual x keys in bursts, without deliberate delays or clipboard paste. For Aorta send Ctrl+S; for Helix send i, the characters, Escape (CSI 27 u), :w and Return. Time from the start of the input sequence until the file reaches the expected new size, polling at 50 μs requested intervals. Verify **every byte** after every save. Allow 65 ms between samples.
- Each process performs five 1-character, three 16-character and three 64-character edits. Take the median per size within each process, then the median across five launches, alternating editor order. Test ext4 on NVMe and tmpfs separately.
- These timings cover input handling and externally visible file changes, not pure keystroke-to-pixel latency, completed disk flushes or compiler diagnostics. Aorta retains synced atomic replacement and checks the previous contents before overwriting. Platelet was installed; the standalone file had no compiler project. Helix had no Blood grammar installed. tmpfs limits storage effects but does not eliminate filesystem overhead. System load, desktop configuration, language support and storage can change the rankings.
